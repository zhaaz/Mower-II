"""Empfängt Tracker-UDP-Daten, parst beide Formate und liefert stabile Messpunkte."""

# lasertracker_receiver.py

import socket
import threading
import time
import math
import re
from typing import Callable

from Lasertracker.lasertracker_state import LasertrackerState, TrackerMeasurement


class LasertrackerReceiver:
    """
    Empfängt Lasertracker-Koordinaten aus einem UDP-Stream,
    z. B. aus Spatial Analyzer / WatchWindow.

    Diese Klasse sendet keine Befehle an den Tracker.
    Sie lauscht nur auf Messdaten.
    """

    def __init__(
            self,
            port: int = 10000,
            bind_ip: str = "0.0.0.0",
            buffer_size: int = 8192,
            stale_threshold_seconds: float = 3.0,
            stable_threshold_mm: float = 0.1,
            stable_required_count: int = 3,
            stable_min_duration_s: float = 0.0,
            on_state_changed: Callable[[LasertrackerState], None] | None = None,
            on_log: Callable[[str], None] | None = None,
            on_error: Callable[[str], None] | None = None,
    ):
        self.port = port
        self.bind_ip = bind_ip
        self.buffer_size = buffer_size

        self.state = LasertrackerState(
            stale_threshold_seconds=stale_threshold_seconds,
            stable_threshold_mm=stable_threshold_mm,
            stable_required_count=stable_required_count,
            stable_min_duration_s=stable_min_duration_s,
        )

        self.on_state_changed = on_state_changed
        self.on_log = on_log
        self.on_error = on_error

        self.socket: socket.socket | None = None
        self.thread: threading.Thread | None = None
        self.running = False

        self._last_receiving_state: bool | None = None
        self._last_stale_state: bool | None = None
        self._last_stable_state: bool | None = None
        self._state_lock = threading.RLock()
        self._raw_datagram_listeners: list[Callable[[bytes, tuple[str, int]], None]] = []
        self._raw_listener_lock = threading.Lock()

    # --------------------------------------------------
    # Start / Stop
    # --------------------------------------------------

    def start(self) -> None:
        if self.running:
            return

        try:
            self.socket = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            self.socket.bind((self.bind_ip, self.port))
            self.socket.settimeout(0.5)

            self.running = True
            self.thread = threading.Thread(target=self._run, daemon=True)
            self.thread.start()

            self._log(f"UDP Receiver gestartet auf {self.bind_ip}:{self.port}")

        except Exception as e:
            self.running = False
            self.socket = None
            self._error(f"UDP Receiver konnte nicht gestartet werden: {e}")

    def stop(self) -> None:
        self.running = False

        if self.socket is not None:
            try:
                self.socket.close()
            except Exception:
                pass

        self.socket = None
        with self._state_lock:
            self.state.clear()
        self._notify_state_changed()
        self._log("UDP Receiver gestoppt")

    # --------------------------------------------------
    # Loop
    # --------------------------------------------------

    def _run(self) -> None:
        while self.running:
            now = time.time()

            with self._state_lock:
                self.state.update_age(now)
            self._log_state_changes()
            self._notify_state_changed()

            try:
                if self.socket is None:
                    break

                data, addr = self.socket.recvfrom(self.buffer_size)

            except socket.timeout:
                continue

            except OSError:
                break

            except Exception as e:
                self._error(f"UDP Empfangsfehler: {e}")
                continue

            self._notify_raw_datagram(data, addr)
            line = self.decode_udp_payload(data)

            try:
                measurement = self.parse_sa_watch_line(line)

                if measurement is not None:
                    with self._state_lock:
                        self.state.update_measurement(measurement)
                    self._log_state_changes()
                    self._notify_state_changed()

                else:
                    self._log(f"Ungültige Messzeile von {addr[0]}:{addr[1]}: {line}")

            except Exception as e:
                self._error(f"Parse-Fehler: {e}")

    # --------------------------------------------------
    # Parsing
    # --------------------------------------------------

    @staticmethod
    def decode_udp_payload(data: bytes) -> str:
        try:
            return data.decode("utf-8").strip()
        except UnicodeDecodeError:
            return data.decode("latin-1").strip()

    @staticmethod
    def parse_sa_watch_line(line: str) -> TrackerMeasurement | None:
        """
        Unterstützte SpatialAnalyzer-Ausgaben sind unter anderem:

        - Watch-/Reportformat mit Pipe-Abschnitten:
          ``...| X, 3744.50, | Y, 1309.42, | Z, 54.65, | Units: (mm) |``
        - Kompaktes CSV-Format, auch mit Exponentialschreibweise:
          ``X,3.74450e+003,Y,1.30942e+003,Z,5.465e+001``
        """

        number = r"[+-]?(?:\d+(?:\.\d*)?|\.\d+)(?:[eE][+-]?\d+)?"
        coordinate_pattern = re.compile(
            rf"(?:^|[|,;])\s*([XYZ])\s*[,=:]\s*({number})",
            flags=re.IGNORECASE,
        )
        coordinates: dict[str, float] = {}
        for axis, value in coordinate_pattern.findall(line):
            coordinates[axis.upper()] = float(value)

        x = coordinates.get("X")
        y = coordinates.get("Y")
        z = coordinates.get("Z")

        unit_match = re.search(
            r"Units\s*:\s*\(?\s*([A-Za-z]+)",
            line,
            flags=re.IGNORECASE,
        )
        unit = unit_match.group(1) if unit_match else "unknown"

        valid = (
            x is not None and y is not None and z is not None
            and math.isfinite(x)
            and math.isfinite(y)
            and math.isfinite(z)
        )

        if not valid:
            return None

        return TrackerMeasurement(
            timestamp=time.time(),
            x=x,
            y=y,
            z=z,
            unit=unit,
            raw=line,
        )

    # --------------------------------------------------
    # Logging Zustandswechsel
    # --------------------------------------------------

    def _log_state_changes(self) -> None:
        if self.state.receiving != self._last_receiving_state:
            if self.state.receiving:
                self._log("UDP-Daten werden empfangen")
            else:
                self._log("Keine UDP-Daten werden empfangen")

            self._last_receiving_state = self.state.receiving

        if self.state.stale != self._last_stale_state:
            if self.state.stale:
                self._log("Messdaten sind veraltet / stale")
            else:
                self._log("Messdaten sind aktuell")

            self._last_stale_state = self.state.stale

        if self.state.stable != self._last_stable_state:
            if self.state.stable:
                self._log("Punkt ist stabil")
            else:
                self._log("Punkt ist nicht stabil")

            self._last_stable_state = self.state.stable

    def capture_stable_point(
            self,
            timeout_s: float = 30.0,
            min_age_after_start_s: float = 0.0,
    ) -> TrackerMeasurement:
        """
        Wartet auf einen neuen stabilen Messpunkt.

        Wichtig:
        Es werden nur Messungen berücksichtigt, die nach Start dieser Funktion
        empfangen wurden. Dadurch kann kein alter stabiler Punkt übernommen werden.
        """

        start_time = time.time()
        start_monotonic = time.monotonic()

        while time.monotonic() - start_monotonic < timeout_s:
            with self._state_lock:
                self.state.update_age(time.time())
                stale = self.state.stale
                recent_points = [
                    measurement
                    for measurement in self.state.recent_measurements
                    if measurement.timestamp >= start_time + min_age_after_start_s
                ]
                points_to_check = self.state.stability_window(recent_points)

            if stale:
                time.sleep(0.05)
                continue

            if points_to_check and self.state.points_are_stable(points_to_check):
                max_spread_mm = self.state.max_pairwise_distance(points_to_check)
                averaged = self.average_measurements(points_to_check, max_spread_mm)
                self._log(
                    "Stabiler Trackerpunkt bestätigt: "
                    f"{averaged.sample_count} Werte über "
                    f"{averaged.window_duration_s:.2f} s, "
                    f"max. Streuung {max_spread_mm:.3f} mm; Mittelwert übernommen"
                )
                return averaged

            time.sleep(0.05)

        with self._state_lock:
            self.state.update_age(time.time())
            points_after_settle = [
                measurement
                for measurement in self.state.recent_measurements
                if measurement.timestamp >= start_time + min_age_after_start_s
            ]
            diagnostic_window = self.state.stability_window(points_after_settle)
            stale = self.state.stale

        if stale or not points_after_settle:
            detail = "keine aktuellen Trackerwerte empfangen"
        elif len(points_after_settle) < self.state.stable_required_count:
            detail = (
                f"nur {len(points_after_settle)}/"
                f"{self.state.stable_required_count} neue Werte empfangen"
            )
        else:
            points_for_spread = diagnostic_window or points_after_settle[-self.state.stable_required_count:]
            spread_mm = self.state.max_pairwise_distance(points_for_spread)
            detail = (
                f"{len(points_after_settle)} neue Werte, letzte maximale "
                f"3D-Streuung {spread_mm:.3f} mm > "
                f"{self.state.stable_threshold_mm:.3f} mm"
            )

        raise TimeoutError(
            f"Timeout nach {float(timeout_s):.1f} s: "
            f"Kein stabiler Lasertracker-Messpunkt ({detail})."
        )

    @staticmethod
    def average_measurements(
            points: list[TrackerMeasurement],
            max_spread_mm: float | None = None,
    ) -> TrackerMeasurement:
        """Bildet den für die Punktaufnahme verwendeten Fenstermittelwert."""
        if not points:
            raise ValueError("Ein leeres Trackerfenster kann nicht gemittelt werden.")

        count = len(points)
        if max_spread_mm is None:
            max_spread_mm = LasertrackerState.max_pairwise_distance(points)
        return TrackerMeasurement(
            timestamp=points[-1].timestamp,
            x=math.fsum(point.x for point in points) / count,
            y=math.fsum(point.y for point in points) / count,
            z=math.fsum(point.z for point in points) / count,
            unit=points[-1].unit,
            raw=points[-1].raw,
            sample_count=count,
            window_duration_s=points[-1].timestamp - points[0].timestamp,
            max_spread_mm=float(max_spread_mm),
        )

    # --------------------------------------------------
    # Callbacks
    # --------------------------------------------------

    def add_raw_datagram_listener(
            self,
            listener: Callable[[bytes, tuple[str, int]], None],
    ) -> None:
        """Registers a passive observer for the unmodified UDP datagrams."""
        with self._raw_listener_lock:
            if listener not in self._raw_datagram_listeners:
                self._raw_datagram_listeners.append(listener)

    def remove_raw_datagram_listener(
            self,
            listener: Callable[[bytes, tuple[str, int]], None],
    ) -> None:
        with self._raw_listener_lock:
            if listener in self._raw_datagram_listeners:
                self._raw_datagram_listeners.remove(listener)

    def _notify_raw_datagram(self, data: bytes, addr: tuple[str, int]) -> None:
        with self._raw_listener_lock:
            listeners = list(self._raw_datagram_listeners)

        for listener in listeners:
            try:
                listener(data, addr)
            except Exception as exc:
                self._error(f"UDP-Rohdaten-Listener fehlgeschlagen: {exc}")

    def _notify_state_changed(self) -> None:
        if self.on_state_changed:
            self.on_state_changed(self.state)

    def _log(self, text: str) -> None:
        if self.on_log:
            self.on_log(text)

    def _error(self, text: str) -> None:
        if self.on_error:
            self.on_error(text)

"""Temporärer Untersuchungsdialog für zufällige Markierungen im XYZ-Arbeitsraum."""

from __future__ import annotations

import queue
import random
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

from App.services.marking_geometry import check_marking_geometry, marker_bounding_radius
from config.mower_config import CONFIG


StateGetter = Callable[[], Any]
LogFunction = Callable[[str], None]

MIN_POINT_COUNT = 1
MAX_POINT_COUNT = 1000


def generate_random_marking_points(
        *,
        count: int,
        shape: str,
        marker_size: float,
        angle_deg: float,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        rng: random.Random | None = None,
) -> list[tuple[float, float]]:
    """Erzeugt Punkte, deren vollständige aktuelle Markierungsform in den Arbeitsraum passt."""
    if count < 1:
        raise ValueError("Die Anzahl muss mindestens 1 sein.")
    radius = marker_bounding_radius(shape=shape, marker_size=marker_size)
    if not (radius >= 0.0 and radius != float("inf")):
        raise ValueError(f"Unbekannte Markierungsform: {shape}")
    if x_max - x_min < 2.0 * radius or y_max - y_min < 2.0 * radius:
        raise ValueError("Die aktuelle Markierung ist größer als der verfügbare Arbeitsraum.")

    generator = rng or random.SystemRandom()
    points: list[tuple[float, float]] = []
    max_attempts = max(100, count * 20)
    for _ in range(max_attempts):
        if len(points) >= count:
            break
        x = generator.uniform(x_min + radius, x_max - radius)
        y = generator.uniform(y_min + radius, y_max - radius)
        check = check_marking_geometry(
            x=x,
            y=y,
            shape=shape,
            marker_size=marker_size,
            angle_deg=angle_deg,
            x_min=x_min,
            x_max=x_max,
            y_min=y_min,
            y_max=y_max,
        )
        if check.shape_fits:
            points.append((x, y))

    if len(points) != count:
        raise RuntimeError(f"Es konnten nur {len(points)} von {count} gültigen Punkten erzeugt werden.")
    return points


def show_investigation_marking_dialog(
        *,
        parent: tk.Misc,
        xyz_worker: Any,
        xyz_state_getter: StateGetter,
        log: LogFunction | None = None,
) -> None:
    """Öffnet den temporären Dialog und startet auf Wunsch reale Markierbewegungen."""
    InvestigationMarkingDialog(
        parent=parent,
        xyz_worker=xyz_worker,
        xyz_state_getter=xyz_state_getter,
        external_log=log,
    ).show()


class InvestigationMarkingDialog:
    """Steuert Erzeugung und sequenzielle Ausführung zufälliger Testpunkte."""

    def __init__(
            self,
            *,
            parent: tk.Misc,
            xyz_worker: Any,
            xyz_state_getter: StateGetter,
            external_log: LogFunction | None,
    ) -> None:
        self.parent = parent
        self.xyz_worker = xyz_worker
        self.xyz_state_getter = xyz_state_getter
        self.external_log = external_log
        self.abort_event = threading.Event()
        self.gui_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.running = False

        self.window = tk.Toplevel(parent)
        self.window.title("Untersuchungen – Punkte markieren")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()

        self.count_var = tk.StringVar(value="10")
        self.status_var = tk.StringVar(value="Bereit.")
        self.progress_var = tk.DoubleVar(value=0.0)
        self._build_ui()
        self.window.protocol("WM_DELETE_WINDOW", self.cancel)
        self.window.bind("<Escape>", lambda _event: self.cancel())
        self._center(500, 270)

    def _build_ui(self) -> None:
        frame = ttk.Frame(self.window, padding=16)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(1, weight=1)

        ttk.Label(
            frame,
            text=(
                "Temporäre Untersuchung: Zufällige Punkte werden im lokalen XYZ-Arbeitsraum "
                "mit der aktuell konfigurierten Markierung abgesteckt. "
                "Beschriftung und Kontrollmessung sind deaktiviert."
            ),
            wraplength=460,
            justify="left",
        ).grid(row=0, column=0, columnspan=2, sticky="ew", pady=(0, 14))

        ttk.Label(frame, text="Anzahl:").grid(row=1, column=0, sticky="w", padx=(0, 10))
        self.count_entry = ttk.Entry(frame, textvariable=self.count_var, width=12)
        self.count_entry.grid(row=1, column=1, sticky="w")

        ttk.Label(frame, textvariable=self.status_var, wraplength=460).grid(
            row=2, column=0, columnspan=2, sticky="ew", pady=(16, 6)
        )
        self.progress = ttk.Progressbar(frame, variable=self.progress_var, maximum=100.0)
        self.progress.grid(row=3, column=0, columnspan=2, sticky="ew", pady=(0, 16))

        buttons = ttk.Frame(frame)
        buttons.grid(row=4, column=0, columnspan=2, sticky="e")
        self.cancel_button = ttk.Button(buttons, text="Abbrechen", command=self.cancel, width=14)
        self.cancel_button.grid(row=0, column=0, padx=(0, 8))
        self.start_button = ttk.Button(buttons, text="Abstecken", command=self.start, width=14)
        self.start_button.grid(row=0, column=1)
        self.window.bind("<Return>", lambda _event: self.start() if not self.running else None)

    def show(self) -> None:
        self.window.after(100, self._process_queue)
        self.count_entry.focus_set()

    def start(self) -> None:
        """Validiert Hardware und Parameter und startet die Markierungen im Hintergrund."""
        if self.running:
            return
        try:
            count = int(self.count_var.get().strip())
            if not MIN_POINT_COUNT <= count <= MAX_POINT_COUNT:
                raise ValueError(f"Die Anzahl muss zwischen {MIN_POINT_COUNT} und {MAX_POINT_COUNT} liegen.")
            self._validate_runtime_state()
            points = self._create_points(count)
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror("Untersuchungen", str(exc), parent=self.window)
            return

        self.running = True
        self.abort_event.clear()
        self.count_entry.configure(state="disabled")
        self.start_button.configure(state="disabled")
        self.status_var.set(f"0/{count} Markierungen ausgeführt.")
        self._log(f"Untersuchung gestartet: {count} zufällige Markierungen ohne Text und Messung.")
        threading.Thread(target=self._run, args=(points,), daemon=True).start()

    def cancel(self) -> None:
        """Schließt den Dialog oder fordert bei laufender Untersuchung einen sicheren Abbruch an."""
        if self.running:
            self.abort_event.set()
            self.cancel_button.configure(state="disabled")
            self.status_var.set("Abbruch angefordert; laufende Markierung wird sicher beendet …")
            return
        self.window.destroy()

    def _create_points(self, count: int) -> list[tuple[float, float]]:
        return generate_random_marking_points(
            count=count,
            shape=str(CONFIG.marker.shape),
            marker_size=float(CONFIG.marker.size_mm),
            angle_deg=float(CONFIG.marker.angle_deg),
            x_min=float(CONFIG.xyz.x_min),
            x_max=float(CONFIG.xyz.x_max),
            y_min=float(CONFIG.xyz.y_min),
            y_max=float(CONFIG.xyz.y_max),
        )

    def _run(self, points: list[tuple[float, float]]) -> None:
        completed = 0
        try:
            z_mark, z_clear, z_travel = self._validated_heights()
            for index, (x, y) in enumerate(points, start=1):
                if self.abort_event.is_set():
                    break
                self.gui_queue.put(("status", f"{index}/{len(points)}: X={x:.3f}, Y={y:.3f} wird markiert."))
                self._send_robot_command(
                    "mark_point",
                    timeout_s=240.0,
                    x=x,
                    y=y,
                    label="",
                    marker_size=float(CONFIG.marker.size_mm),
                    marker_shape=str(CONFIG.marker.shape),
                    text_height=float(CONFIG.marker.text_height_mm),
                    angle_deg=float(CONFIG.marker.angle_deg),
                    z_mark_mm=z_mark,
                    z_clear_mm=z_clear,
                    z_travel_mm=z_travel,
                )
                completed = index
                self._log(f"Untersuchung {index}/{len(points)}: X={x:.3f}, Y={y:.3f} markiert.")
                self.gui_queue.put(("progress", (completed, len(points))))
            self.gui_queue.put(("finished", (completed, len(points), self.abort_event.is_set())))
        except Exception as exc:
            self._log(f"FEHLER bei Untersuchung: {exc}")
            self.gui_queue.put(("error", str(exc)))

    def _validate_runtime_state(self) -> None:
        state = self.xyz_state_getter()
        if state is None or not bool(getattr(state, "connected", False)):
            raise RuntimeError("XYZ ist nicht verbunden.")
        if not bool(getattr(state, "homed", False)):
            raise RuntimeError("XYZ muss vor der Untersuchung vollständig referenziert sein.")
        self._validated_heights()

    @staticmethod
    def _validated_heights() -> tuple[float, float, float]:
        z_mark = float(CONFIG.marker.z_mark_mm)
        z_clear = float(CONFIG.marker.z_clear_mm)
        z_travel = float(CONFIG.marker.z_travel_mm)
        if not z_mark <= z_clear <= z_travel:
            raise ValueError("Erwartet wird Z_MARK <= Z_CLEAR <= Z_TRAVEL.")
        if not all(float(CONFIG.xyz.z_min) <= value <= float(CONFIG.xyz.z_max) for value in (z_mark, z_clear, z_travel)):
            raise ValueError("Mindestens eine Markerhöhe liegt außerhalb des Z-Arbeitsraums.")
        return z_mark, z_clear, z_travel

    def _send_robot_command(self, command: str, timeout_s: float, **kwargs: Any) -> None:
        self.xyz_worker.send_command(command, **kwargs)
        started = time.monotonic()
        while time.monotonic() - started < timeout_s:
            state = self.xyz_state_getter()
            try:
                queue_empty = self.xyz_worker.command_queue.empty()
            except Exception:
                queue_empty = True
            if queue_empty and not bool(getattr(state, "busy", False)):
                error_text = str(getattr(state, "error_text", "") or "")
                if error_text:
                    raise RuntimeError(error_text)
                return
            time.sleep(0.05)
        raise TimeoutError("Timeout beim Warten auf die XYZ-Markierung.")

    def _process_queue(self) -> None:
        try:
            while True:
                kind, payload = self.gui_queue.get_nowait()
                if kind == "status":
                    self.status_var.set(str(payload))
                elif kind == "progress":
                    current, total = payload
                    self.progress_var.set(100.0 * current / total if total else 0.0)
                elif kind == "error":
                    self._finish_controls()
                    messagebox.showerror("Untersuchungen", str(payload), parent=self.window)
                elif kind == "finished":
                    completed, total, aborted = payload
                    self._finish_controls()
                    if aborted:
                        messagebox.showinfo(
                            "Untersuchung abgebrochen",
                            f"{completed}/{total} Markierungen wurden ausgeführt.",
                            parent=self.window,
                        )
                    else:
                        self.status_var.set(f"Abgeschlossen: {completed}/{total} Markierungen.")
                        messagebox.showinfo(
                            "Untersuchung abgeschlossen",
                            f"{completed} zufällige Punkte wurden abgesteckt.",
                            parent=self.window,
                        )
        except queue.Empty:
            pass
        if self.window.winfo_exists():
            self.window.after(100, self._process_queue)

    def _finish_controls(self) -> None:
        self.running = False
        self.count_entry.configure(state="normal")
        self.start_button.configure(state="normal")
        self.cancel_button.configure(state="normal")

    def _log(self, text: str) -> None:
        if self.external_log is not None:
            self.external_log(f"[Untersuchungen] {text}")

    def _center(self, width: int, height: int) -> None:
        self.window.update_idletasks()
        x = self.parent.winfo_rootx() + max((self.parent.winfo_width() - width) // 2, 0)
        y = self.parent.winfo_rooty() + max((self.parent.winfo_height() - height) // 2, 0)
        self.window.geometry(f"{width}x{height}+{x}+{y}")

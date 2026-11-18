"""Koordiniert Hauptfenster, Hardwarekomponenten, Projekte und Bedienabläufe."""

# App/mower_operator_app.py
# Version 18: Projektroot aus Dateipfad der App ermitteln

from __future__ import annotations

import json
import math
import os
import sys
import time
import webbrowser
from datetime import datetime
from pathlib import Path
from typing import Any
import tkinter as tk
from tkinter import Menu, filedialog, messagebox, ttk

import customtkinter as ctk

def find_project_root() -> Path:
    """
    Ermittelt den Projektroot aus dem Speicherort dieser Datei.

    Erwartete Lage:
        Mower_II/App/mower_operator_app.py

    Damit ist der Pfad unabhängig vom aktuellen Arbeitsverzeichnis
    der PyCharm-Run-Configuration.
    """
    if bool(getattr(sys, "frozen", False)):
        return Path(sys.executable).resolve().parent

    app_file = Path(__file__).resolve()

    for parent in app_file.parents:
        if (parent / "config" / "mower_config.py").exists():
            return parent

    # Fallback für den normalen Fall: App/mower_operator_app.py
    return app_file.parents[1]


PROJECT_ROOT = find_project_root()
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

STARTUP_IMPORT_ERRORS: list[str] = []


def _record_startup_import_error(component: str, exc: Exception) -> None:
    message = f"{component}: {type(exc).__name__}: {exc}"
    STARTUP_IMPORT_ERRORS.append(message)
    try:
        startup_log_dir = PROJECT_ROOT / "data" / "logs"
        startup_log_dir.mkdir(parents=True, exist_ok=True)
        with (startup_log_dir / "startup_import_errors.log").open(
                "a",
                encoding="utf-8",
        ) as stream:
            stream.write(
                f"[{datetime.now().isoformat(timespec='seconds')}] {message}\n"
            )
    except Exception:
        pass


try:
    from config.mower_config import CONFIG, CONFIG_PATH, reload_active_config
except Exception as exc:
    CONFIG = None
    CONFIG_PATH = None
    reload_active_config = None
    _record_startup_import_error("Konfiguration", exc)

try:
    from App.map_view import MapView
    from App.stakeout_point import StakeoutPoint, create_demo_points, load_points_from_txt
except Exception as exc:
    _record_startup_import_error("Kernmodule Map/Punktdaten", exc)
    raise

try:
    from App.ui.classic_style import (
        apply_classic_style,
        FONT_FAMILY,
        FONT_NORMAL,
        FONT_BOLD,
        FONT_SECTION,
        FONT_TITLE,
        FONT_MONO,
    )
except Exception as exc:
    apply_classic_style = None
    FONT_FAMILY = "Segoe UI"
    FONT_NORMAL = ("Segoe UI", 9)
    FONT_BOLD = ("Segoe UI", 9, "bold")
    FONT_SECTION = ("Segoe UI", 10, "bold")
    FONT_TITLE = ("Segoe UI", 12, "bold")
    FONT_MONO = ("Consolas", 9)
    _record_startup_import_error("UI-Stile", exc)

try:
    from App.dialogs.xyz_connect_dialog import show_xyz_connect_dialog
except Exception as exc:
    show_xyz_connect_dialog = None
    _record_startup_import_error("XYZ-Verbindungsdialog", exc)

try:
    from App.dialogs.serial_connect_dialog import show_serial_connect_dialog
except Exception as exc:
    show_serial_connect_dialog = None
    _record_startup_import_error("Serieller Verbindungsdialog", exc)

try:
    from App.dialogs.xyz_manual_move_dialog import show_xyz_manual_move_dialog
except Exception as exc:
    show_xyz_manual_move_dialog = None
    _record_startup_import_error("XYZ-Handfahrdialog", exc)

try:
    from App.services.project_file import (
        export_points_txt,
        export_project_txt,
        load_project_file,
        save_project_file,
    )
except Exception as exc:
    export_points_txt = None
    export_project_txt = None
    load_project_file = None
    save_project_file = None
    _record_startup_import_error("Projektdatei-Service", exc)

try:
    from App.services.session_autosave import SessionAutosaveManager
except Exception as exc:
    SessionAutosaveManager = None
    _record_startup_import_error("Sitzungs-Autosave", exc)

try:
    from App.services.marking_geometry import marker_bounding_radius, polygon_contains_circle
    from App.services.point_reachability import apply_reachability_to_points, evaluate_points_reachability
except Exception as exc:
    marker_bounding_radius = None
    polygon_contains_circle = None
    apply_reachability_to_points = None
    evaluate_points_reachability = None
    _record_startup_import_error("Erreichbarkeitsprüfung", exc)

try:
    from XYZ_Robot.xyz_robot_worker import XYZRobotWorker
except Exception as exc:
    XYZRobotWorker = None
    _record_startup_import_error("XYZ-Worker", exc)

try:
    from Murata.murata_worker import MurataWorker
except Exception as exc:
    MurataWorker = None
    _record_startup_import_error("Murata-Worker", exc)

try:
    from GYEMS.gyems_worker import GyemsWorker
except Exception as exc:
    GyemsWorker = None
    _record_startup_import_error("GYEMS-Worker", exc)

try:
    from Lasertracker.lasertracker_receiver import LasertrackerReceiver
except Exception as exc:
    LasertrackerReceiver = None
    _record_startup_import_error("Lasertracker-Receiver", exc)

try:
    from App.dialogs.tracker_udp_test_dialog import show_tracker_udp_test_dialog
except Exception as exc:
    show_tracker_udp_test_dialog = None
    _record_startup_import_error("Tracker UDP-Rohdatentest", exc)

try:
    from App.dialogs.trafo_dialog import show_trafo_dialog
except Exception as exc:
    show_trafo_dialog = None
    _record_startup_import_error("Transformationsdialog", exc)

try:
    from App.dialogs.marker_offset_calibration_dialog import show_marker_offset_calibration_dialog
except Exception as exc:
    show_marker_offset_calibration_dialog = None
    _record_startup_import_error("Marker-/Reflektorkalibrierung", exc)

try:
    from App.dialogs.marker_height_calibration_dialog import show_marker_height_calibration_dialog
except Exception as exc:
    show_marker_height_calibration_dialog = None
    _record_startup_import_error("Marker-Höhendialog", exc)

try:
    from App.dialogs.point_marking_dialog import show_point_marking_dialog
except Exception as exc:
    show_point_marking_dialog = None
    _record_startup_import_error("Punktmarkierungsdialog", exc)

try:
    from App.dialogs.test_marking_dialog import show_test_marking_dialog
except Exception as exc:
    show_test_marking_dialog = None
    _record_startup_import_error("Testmarkierungsdialog", exc)

try:
    from App.dialogs.investigation_marking_dialog import show_investigation_marking_dialog
except Exception as exc:
    show_investigation_marking_dialog = None
    _record_startup_import_error("Untersuchungsdialog", exc)

try:
    from App.dialogs.point_viewer_dialog import show_point_viewer_dialog
except Exception as exc:
    show_point_viewer_dialog = None
    _record_startup_import_error("Punktviewer", exc)

try:
    from App.dialogs.free_point_import_dialog import show_free_point_import_dialog
except Exception as exc:
    show_free_point_import_dialog = None
    _record_startup_import_error("Freier Punktimport", exc)

try:
    from App.dialogs.system_initialization_dialog import show_system_initialization_dialog
except Exception as exc:
    show_system_initialization_dialog = None
    _record_startup_import_error("Systeminitialisierungsdialog", exc)

try:
    from App.dialogs.murata_drift_dialog import show_murata_drift_dialog
except Exception as exc:
    show_murata_drift_dialog = None
    _record_startup_import_error("Murata-Driftdialog", exc)

try:
    from App.dialogs.murata_test_dialog import show_murata_test_dialog
except Exception as exc:
    show_murata_test_dialog = None
    _record_startup_import_error("Murata-Testdialog", exc)

try:
    from App.dialogs.gyems_diagnostic_dialog import show_gyems_diagnostic_dialog
except Exception as exc:
    show_gyems_diagnostic_dialog = None
    _record_startup_import_error("GYEMS-Diagnosedialog", exc)

try:
    from Transformation.trafo_manager import TrafoManager
except Exception as exc:
    TrafoManager = None
    _record_startup_import_error("TrafoManager", exc)

try:
    from Transformation.coordinate_mapper import CoordinateMapper, RobotWorkspace
except Exception as exc:
    CoordinateMapper = None
    RobotWorkspace = None
    _record_startup_import_error("Koordinatenabbildung", exc)

try:
    from App.services.map_visualization import build_map_visualization_state
except Exception as exc:
    build_map_visualization_state = None
    _record_startup_import_error("Kartenvisualisierung", exc)

try:
    from App.services.reflector_aiming import (
        Point2D,
        ReflectorAimCalculator,
        ReflectorAimConfig,
    )
except Exception as exc:
    Point2D = None
    ReflectorAimCalculator = None
    ReflectorAimConfig = None
    _record_startup_import_error("Reflektornachführung", exc)


def project_path(relative_path: str | Path) -> Path:
    """
    Wandelt einen relativen Projektpfad aus der Config in einen absoluten Pfad um.
    Absolute Pfade bleiben unverändert.
    """
    path = Path(relative_path)

    if path.is_absolute():
        return path

    return PROJECT_ROOT / path


def get_tracker_station_file() -> Path:
    """
    Liefert den konfigurierten Pfad zur Trackerstationsdatei.
    Fallback: data/tracker_station.txt
    """
    if CONFIG is not None and hasattr(CONFIG, "paths"):
        return project_path(CONFIG.paths.tracker_station_file)

    return PROJECT_ROOT / "data" / "tracker" / "tracker_station.txt"


def get_configured_directory(name: str, fallback: str) -> Path:
    configured = fallback
    if CONFIG is not None and hasattr(CONFIG, "paths"):
        configured = str(getattr(CONFIG.paths, name, fallback))
    path = project_path(configured)
    path.mkdir(parents=True, exist_ok=True)
    return path


class OperatorMapView(MapView):
    """Helle Kartenansicht für die klassische Operator-Oberfläche."""

    REFLECTOR_ZOOM_SIZE_MM = 1000.0

    COLOR_CANVAS = "#eeeeee"
    COLOR_GRID = "#d6d6d6"
    COLOR_AXIS = "#b8b8b8"
    COLOR_TEXT = "#222222"
    COLOR_BUTTON = "#f7f7f7"
    COLOR_BUTTON_BORDER = "#9e9e9e"
    COLOR_WORKSPACE_FILL = "#eaf6fb"
    COLOR_WORKSPACE_OUTLINE = "#0086a8"

    def _draw_background_grid(self) -> None:
        import math

        canvas_w = max(self.canvas.winfo_width(), 1)
        canvas_h = max(self.canvas.winfo_height(), 1)

        self.canvas.create_rectangle(0, 0, canvas_w, canvas_h, fill=self.COLOR_CANVAS, outline="")

        grid_mm = self._nice_length(max(50.0, 80.0 / max(self.scale_px_per_mm, 0.001)))

        left_world, top_world = self.screen_to_world(0, 0)
        right_world, bottom_world = self.screen_to_world(canvas_w, canvas_h)

        min_x = min(left_world, right_world)
        max_x = max(left_world, right_world)
        min_y = min(bottom_world, top_world)
        max_y = max(bottom_world, top_world)

        start_x = math.floor(min_x / grid_mm) * grid_mm
        end_x = math.ceil(max_x / grid_mm) * grid_mm
        start_y = math.floor(min_y / grid_mm) * grid_mm
        end_y = math.ceil(max_y / grid_mm) * grid_mm

        x = start_x
        while x <= end_x:
            sx1, sy1 = self.world_to_screen(x, min_y)
            sx2, sy2 = self.world_to_screen(x, max_y)
            fill = self.COLOR_AXIS if abs(x) < 1e-9 else self.COLOR_GRID
            width = 2 if abs(x) < 1e-9 else 1
            self.canvas.create_line(sx1, sy1, sx2, sy2, fill=fill, width=width)
            x += grid_mm

        y = start_y
        while y <= end_y:
            sx1, sy1 = self.world_to_screen(min_x, y)
            sx2, sy2 = self.world_to_screen(max_x, y)
            fill = self.COLOR_AXIS if abs(y) < 1e-9 else self.COLOR_GRID
            width = 2 if abs(y) < 1e-9 else 1
            self.canvas.create_line(sx1, sy1, sx2, sy2, fill=fill, width=width)
            y += grid_mm

    def _draw_robot_workspace(self) -> None:
        if not self.robot_workspace_polygon:
            return

        coords: list[float] = []
        for x, y in self.robot_workspace_polygon:
            sx, sy = self.world_to_screen(x, y)
            coords.extend([sx, sy])

        if len(coords) >= 6:
            self.canvas.create_polygon(
                *coords,
                fill=self.COLOR_WORKSPACE_FILL,
                outline=self.COLOR_WORKSPACE_OUTLINE,
                width=2,
                stipple="gray12",
            )

    def _draw_tracker(self) -> None:
        if self.tracker_position is None:
            return

        x, y = self.tracker_position
        sx, sy = self.world_to_screen(x, y)
        r = 10

        self.canvas.create_oval(sx - r, sy - r, sx + r, sy + r, outline="#f57c00", width=2)
        self.canvas.create_line(sx - 14, sy, sx + 14, sy, fill="#f57c00", width=2)
        self.canvas.create_line(sx, sy - 14, sx, sy + 14, fill="#f57c00", width=2)
        self.canvas.create_text(
            sx + 14,
            sy - 14,
            text="Lasertracker",
            fill="#f57c00",
            anchor="sw",
            font=("Segoe UI", 9),
        )

    def _draw_points(self) -> None:
        for point in self.points:
            sx, sy = self.world_to_screen(point.x, point.y)

            radius = 6
            fill = "#1976d2"
            outline = "#ffffff"
            width = 1

            if point.reachable:
                fill = "#2e7d32"
                outline = "#ffffff"
                width = 2

            if point.marked:
                fill = "#9e9e9e"
                outline = "#616161"
                width = 1

            if point.selected:
                outline = "#f9a825"
                width = 3
                radius = 8

            self.canvas.create_oval(
                sx - radius,
                sy - radius,
                sx + radius,
                sy + radius,
                fill=fill,
                outline=outline,
                width=width,
            )

            self.canvas.create_text(
                sx + 10,
                sy - 10,
                text=point.name,
                fill=self.COLOR_TEXT,
                anchor="sw",
                font=("Segoe UI", 9),
            )

    def _draw_scale_bar(self) -> None:
        canvas_w = max(self.canvas.winfo_width(), 1)
        canvas_h = max(self.canvas.winfo_height(), 1)

        visible_width_mm = canvas_w / max(self.scale_px_per_mm, 0.001)
        length_mm = self._nice_length(visible_width_mm / 5.0)
        length_px = length_mm * self.scale_px_per_mm

        x2 = canvas_w - 28
        y = canvas_h - 28
        x1 = x2 - length_px

        self.canvas.create_line(x1, y, x2, y, fill=self.COLOR_TEXT, width=3)
        self.canvas.create_line(x1, y - 5, x1, y + 5, fill=self.COLOR_TEXT, width=2)
        self.canvas.create_line(x2, y - 5, x2, y + 5, fill=self.COLOR_TEXT, width=2)
        self.canvas.create_text(
            (x1 + x2) / 2.0,
            y - 10,
            text=f"{length_mm:g} mm",
            fill=self.COLOR_TEXT,
            anchor="s",
            font=("Segoe UI", 9),
        )

    def _draw_view_buttons(self) -> None:
        button_specs = [
            ("+", "zoom_in"),
            ("-", "zoom_out"),
            ("[]", "zoom_all"),
            ("R", "zoom_reflector"),
        ]

        size = 28
        gap = 6
        total_width = len(button_specs) * size + (len(button_specs) - 1) * gap
        x0 = max(self.canvas.winfo_width() - total_width - 16, 8)
        y0 = 10

        for index, (label, tag_name) in enumerate(button_specs):
            x1 = x0 + index * (size + gap)
            y1 = y0
            x2 = x1 + size
            y2 = y1 + size
            tag = f"view_button_{tag_name}"

            self.canvas.create_rectangle(
                x1,
                y1,
                x2,
                y2,
                fill=self.COLOR_BUTTON,
                outline=self.COLOR_BUTTON_BORDER,
                width=1,
                tags=("view_button", tag),
            )
            self.canvas.create_text(
                (x1 + x2) / 2.0,
                (y1 + y2) / 2.0,
                text=label,
                fill=self.COLOR_TEXT,
                font=("Segoe UI", 10, "bold"),
                tags=("view_button", tag),
            )

    def zoom_reflector(self) -> None:
        """Zentriert die Karte auf den Reflektor und zeigt ca. 1 m Umgebung."""

        if self.robot_reflector_position is None:
            return

        self.view_center_x = float(self.robot_reflector_position[0])
        self.view_center_y = float(self.robot_reflector_position[1])

        canvas_w = max(self.canvas.winfo_width(), 1)
        canvas_h = max(self.canvas.winfo_height(), 1)
        margin_px = 40.0
        usable_w = max(canvas_w - 2.0 * margin_px, 1.0)
        usable_h = max(canvas_h - 2.0 * margin_px, 1.0)
        self.scale_px_per_mm = max(
            min(
                usable_w / self.REFLECTOR_ZOOM_SIZE_MM,
                usable_h / self.REFLECTOR_ZOOM_SIZE_MM,
            ),
            0.0001,
        )
        self.redraw()

    def _handle_view_button_click(self, sx: float, sy: float) -> bool:
        actions = [self.zoom_in, self.zoom_out, self.zoom_all, self.zoom_reflector]
        size = 28
        gap = 6
        total_width = len(actions) * size + (len(actions) - 1) * gap
        x0 = max(self.canvas.winfo_width() - total_width - 16, 8)
        y0 = 10

        for index, action in enumerate(actions):
            x1 = x0 + index * (size + gap)
            y1 = y0
            x2 = x1 + size
            y2 = y1 + size

            if x1 <= sx <= x2 and y1 <= sy <= y2:
                action()
                return True

        return False


class MowerOperatorApp(ctk.CTk):
    """
    Klassische Bedienoberfläche für das Mower-Abstecksystem.

    Ziel dieser Version:
        - helle/graue Windows-artige Bedienoberfläche
        - Standard-Menüleiste statt eigener MenuBand
        - Punktliste links
        - 2D-Ansicht in der Mitte
        - Status und Live-Werte rechts
        - aktuelle Aktion unten

    Die Hardwarelogik ist bewusst so gehalten, dass vorhandene Dialoge und
    spätere echte Komponenten schrittweise eingehangen werden können.
    """

    COLOR_BG = "#f2f2f2"
    COLOR_PANEL = "#ffffff"
    COLOR_PANEL_ALT = "#f7f7f7"
    COLOR_BORDER = "#c8c8c8"
    COLOR_TEXT = "#111111"
    COLOR_MUTED = "#555555"
    COLOR_GREEN = "#1f9d55"
    COLOR_RED = "#c62828"
    COLOR_YELLOW = "#d6a100"

    def __init__(self) -> None:
        super().__init__()

        if apply_classic_style is not None:
            apply_classic_style(self)

        self.title("Mower II - Abstecksystem")
        self.geometry("1500x880")
        self.minsize(1200, 720)
        self.configure(fg_color=self.COLOR_BG)

        self.points: list[StakeoutPoint] = []
        self.selected_point_name: str | None = None
        self.project_path: Path | None = None

        logs_dir = get_configured_directory("log_dir", "data/logs")
        logs_dir.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.log_file_path = logs_dir / f"mower_operator_{timestamp}.log"

        self.autosave_manager: Any | None = None
        self._autosave_suspended = False
        if SessionAutosaveManager is not None:
            autosave_dir = get_configured_directory("projects_dir", "data/projekte") / "autosave"
            self.autosave_manager = SessionAutosaveManager(autosave_dir)

        # Komponentenstatus
        self.xyz_ready = False
        self.tracker_ready = False
        self.drehmotor_ready = False
        self.gyro_ready = False

        # Systemstatus
        self.homing_done = False
        self.trafo_valid = False
        self.arn_active = False
        self.tracker_data_current = False

        # Lasertrackerkoordinaten
        self.tracker_station_xyz: tuple[float, float, float] | None = None
        self.current_lt_measurement_xyz: tuple[float, float, float] | None = None
        # Letzte gültige Reflektormessung für die Live-Kartenpose.
        # Wenn die Tracker-Messung kurzzeitig ausfaellt, darf die Karte nicht
        # auf die statische Transformationspose zurückspringen. Stattdessen
        # bleibt die letzte bekannte Reflektorposition als Anker erhalten.
        self.last_live_reflector_lt_xyz: tuple[float, float, float] | None = None

        # Kompatibilität zu bisherigen Namen aus der V3/V5-Oberfläche
        self.xyz_connected = False
        self.tracker_started = False
        self.skr_connected = False
        self.gyems_connected = False

        # Spaetere echte Komponenten können hier gesetzt werden.
        self.xyz_worker: Any | None = None
        self.xyz_state: Any | None = None
        self.transformation_z_prepare_pending = False
        self.transformation_z_prepare_started = False
        self.transformation_z_prepare_deadline = 0.0
        self.tracker_receiver: Any | None = None
        self.tracker_state: Any | None = None
        self.gyro_worker: Any | None = None
        self.gyro_state: Any | None = None
        self.gyems_worker: Any | None = None
        self.gyems_state: Any | None = None

        # Orientierung der Wagen-/Roboter-X-Achse im Lasertracker-XY-System.
        # Referenz kommt aus der aktiven Transformation; der Murata liefert danach
        # nur die relative Winkeländerung seit dem Nullsetzen.
        self.gyro_reference_angle_deg: float | None = None
        self.gyro_lt_reference_orientation_deg: float | None = None

        # Sicherheitsüberwachung nach gültiger Transformation:
        # Wenn sich der Murata-Winkel danach merklich ändert, ist die
        # Transformation für den aktuellen Wagenzustand nicht mehr gültig.
        try:
            self.trafo_gyro_invalid_threshold_deg: float = float(
                getattr(getattr(CONFIG, "transformation", None), "gyro_invalid_threshold_deg", 0.03)
            )
        except Exception:
            self.trafo_gyro_invalid_threshold_deg = 0.03

        # Reflektornachführung: Der Reflektor wird bei der Initialisierung
        # mechanisch auf den Tracker ausgerichtet. Die Nachführung arbeitet
        # daher relativ zu dieser Referenzausrichtung, nicht mit einem
        # absoluten mechanischen Motorwinkel.
        self.reflector_aim_calculator: Any | None = None
        self.reflector_aim_result: Any | None = None
        self.reflector_aim_reference_bearing_robot_deg: float | None = None
        self.reflector_aim_relative_target_deg: float | None = None
        self.reflector_aim_relative_error_deg: float | None = None
        self.reflector_aim_direction_sign: float = 1.0

        # ARN-Regelung Stufe 1: defensiver P-Regler auf GYEMS-Speed.
        # Die Nachführung arbeitet nur, wenn ARN aktiv ist und alle
        # benötigten Live-Daten gültig sind. Bei ungültigem Zustand wird
        # der Motor per Speed=0 gestoppt.
        self.arn_control_kp: float = 2.0
        self.arn_control_deadband_deg: float = 0.5
        self.arn_control_max_speed_dps: float = 20.0
        self.arn_command_interval_s: float = 0.15
        if CONFIG is not None and getattr(CONFIG, "arn", None) is not None:
            arn_config = getattr(CONFIG, "arn")
            self.arn_control_kp = float(getattr(arn_config, "kp", self.arn_control_kp))
            self.arn_control_deadband_deg = float(getattr(arn_config, "deadband_deg", self.arn_control_deadband_deg))
            self.arn_control_max_speed_dps = float(getattr(arn_config, "max_speed_deg_s", self.arn_control_max_speed_dps))
            self.arn_command_interval_s = max(0.01, float(getattr(arn_config, "command_interval_ms", 150)) / 1000.0)
            self.reflector_aim_direction_sign = float(getattr(arn_config, "direction_sign", self.reflector_aim_direction_sign))
        self.arn_speed_cmd_dps: float | None = None
        self._arn_last_sent_speed_dps: float | None = None
        self._arn_last_log_state: str | None = None
        self._arn_last_command_time_s: float = 0.0

        if ReflectorAimCalculator is not None and ReflectorAimConfig is not None and Point2D is not None:
            self.reflector_aim_calculator = ReflectorAimCalculator(
                ReflectorAimConfig(
                    gyems_zero_offset_deg=0.0,
                    gyems_direction_sign=1.0,
                    pivot_from_reflector_robot_mm=Point2D(0.0, 0.0),
                )
            )

        # Live-Kartenupdate: Sensoren laufen schneller, die Anzeige wird
        # bewusst auf ca. 5 Hz begrenzt.
        self.map_update_interval_ms = 200
        self._last_map_update_time_s = 0.0
        self._pending_map_update_after_id: str | None = None

        # Letzte berechnete Wagenvisualisierung für die Karte.
        # Diese Daten sind ausschließlich Anzeigezustand. Wenn die
        # Absteck-Transformation durch Bewegung ungültig wird, bleibt der
        # Wagen in der Karte sichtbar, wird aber nicht für Markierung oder
        # Erreichbarkeit verwendet.
        self._last_robot_map_visualization_state: Any | None = None

        if TrafoManager is not None:
            self.trafo_manager = TrafoManager()
        else:
            self.trafo_manager = None

        self.status_indicators: dict[str, ctk.CTkLabel] = {}

        self._build_ui()
        self._bind_hotkeys()
        if STARTUP_IMPORT_ERRORS:
            self.log("Beim Programmstart wurden Importfehler erkannt:")
            for import_error in STARTUP_IMPORT_ERRORS:
                self.log(f"  {import_error}")

        if CONFIG is None:
            config_error = next(
                (
                    error
                    for error in STARTUP_IMPORT_ERRORS
                    if error.startswith("Konfiguration:")
                ),
                "Konfiguration konnte nicht geladen werden.",
            )
            self.after(
                200,
                lambda text=config_error: messagebox.showerror(
                    "Konfigurationsfehler",
                    text,
                    parent=self,
                ),
            )
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self.set_current_action("Bereit.")
        self.update_status()

        self.protocol("WM_DELETE_WINDOW", self.on_close)
        self.after(350, self._offer_autosave_recovery)

    # --------------------------------------------------
    # UI
    # --------------------------------------------------


    def _configure_operator_tree_styles(self) -> None:
        style = ttk.Style(self)
        style.configure(
            "Operator.Treeview",
            font=FONT_NORMAL,
            rowheight=25,
            background="#ffffff",
            fieldbackground="#ffffff",
            foreground=self.COLOR_TEXT,
        )
        style.configure(
            "Operator.Treeview.Heading",
            font=FONT_BOLD,
            background="#f0f0f0",
            foreground=self.COLOR_TEXT,
        )
        style.map(
            "Operator.Treeview",
            background=[("selected", "#d9eaff")],
            foreground=[("selected", self.COLOR_TEXT)],
        )

    def _build_ui(self) -> None:
        self._configure_operator_tree_styles()
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)
        self.grid_rowconfigure(1, weight=0)

        self._build_standard_menu()
        self._build_main_area()
        self._build_action_bar()

    def _build_standard_menu(self) -> None:
        menu_bar = Menu(self)

        file_menu = Menu(menu_bar, tearoff=False)
        project_menu = Menu(file_menu, tearoff=False)
        project_menu.add_command(label="Neues Projekt", command=self.new_project_dialog)
        project_menu.add_command(label="Projekt laden...", command=self.load_project_dialog)
        project_menu.add_command(label="Projekt speichern [Ctrl+S]", command=self.save_project)
        project_menu.add_command(label="Projekt speichern unter...", command=self.save_project_as)
        file_menu.add_cascade(label="Projekt", menu=project_menu)

        points_menu = Menu(file_menu, tearoff=False)
        points_menu.add_command(label="Punktdatei importieren...", command=self.load_points_dialog)
        points_menu.add_command(label="Freier Import...", command=self.load_points_flexible_dialog)
        points_menu.add_command(label="Punktviewer öffnen...", command=self.show_point_viewer)
        points_menu.add_separator()
        points_menu.add_command(label="Punkte löschen...", command=self.clear_points_dialog)
        file_menu.add_cascade(label="Punkte", menu=points_menu)

        export_menu = Menu(file_menu, tearoff=False)
        export_menu.add_command(label="Export...", command=self.export_points_txt_dialog)
        export_menu.add_command(label="Full Export...", command=self.export_project_txt_dialog)
        file_menu.add_cascade(label="Export", menu=export_menu)
        file_menu.add_separator()
        file_menu.add_command(label="Log öffnen", command=self.open_log_file)
        file_menu.add_separator()
        file_menu.add_command(label="Beenden", command=self.on_close)
        menu_bar.add_cascade(label="Datei", menu=file_menu)

        xyz_menu = Menu(menu_bar, tearoff=False)
        xyz_menu.add_command(label="Verbinden", command=self.connect_xyz)
        xyz_menu.add_command(label="Trennen", command=self.disconnect_xyz)
        xyz_menu.add_separator()
        xyz_menu.add_command(label="Homing", command=self.home_xyz)
        xyz_menu.add_command(label="XYZ bedienen...", command=self.move_xyz_to_position_dialog)
        menu_bar.add_cascade(label="XYZ", menu=xyz_menu)

        tracker_menu = Menu(menu_bar, tearoff=False)
        tracker_menu.add_command(label="UDP-Empfang starten", command=self.start_tracker)
        tracker_menu.add_command(label="UDP-Empfang stoppen", command=self.stop_tracker)
        tracker_menu.add_command(label="UDP-Rohdatentest...", command=self.show_tracker_udp_test)
        tracker_menu.add_separator()
        tracker_menu.add_command(label="Station laden", command=self.load_tracker_station_default)
        tracker_menu.add_command(label="Station aus Datei wählen...", command=self.load_tracker_position_dialog)
        menu_bar.add_cascade(label="Tracker", menu=tracker_menu)

        motor_menu = Menu(menu_bar, tearoff=False)
        motor_menu.add_command(label="Verbinden", command=self.connect_drehmotor)
        motor_menu.add_command(label="Trennen", command=self.disconnect_drehmotor)
        motor_menu.add_separator()
        motor_menu.add_command(label="Status anzeigen", command=self.show_drehmotor_status)
        motor_menu.add_command(label="GYEMS Diagnose...", command=self.show_gyems_diagnostic_dialog)
        menu_bar.add_cascade(label="Drehmotor", menu=motor_menu)

        gyro_menu = Menu(menu_bar, tearoff=False)
        gyro_menu.add_command(label="Verbinden", command=self.connect_gyro)
        gyro_menu.add_command(label="Trennen", command=self.disconnect_gyro)
        gyro_menu.add_separator()
        gyro_menu.add_command(label="Winkel auf 0 setzen", command=self.reset_gyro_angle)
        gyro_menu.add_command(label="Drift bestimmen", command=self.determine_gyro_drift)
        gyro_menu.add_separator()
        gyro_menu.add_command(label="Status anzeigen", command=self.show_gyro_status)
        gyro_menu.add_command(label="Murata-Test...", command=self.show_murata_test)
        menu_bar.add_cascade(label="Murata", menu=gyro_menu)

        system_menu = Menu(menu_bar, tearoff=False)
        system_menu.add_command(label="Initialisieren [Ctrl+I]", command=self.initialize_system)
        system_menu.add_separator()
        system_menu.add_command(label="Transformation starten [Ctrl+T]", command=self.start_transformation)
        system_menu.add_command(label="Marker-/Reflektorkalibrierung [Ctrl+K]", command=self.offset_calibration)
        system_menu.add_command(label="Markerhöhe kalibrieren [Ctrl+H]", command=self.calibrate_marker_height)
        system_menu.add_command(label="Punkte markieren [Ctrl+A]", command=self.mark_points_dialog)
        system_menu.add_command(label="Testmarkierung...", command=self.test_marking_dialog)
        system_menu.add_separator()
        system_menu.add_command(label="ARN aktivieren", command=self.activate_arn)
        system_menu.add_command(label="ARN deaktivieren", command=self.deactivate_arn)
        system_menu.add_separator()
        system_menu.add_command(label="Aktive Config anzeigen", command=self.show_active_config)
        system_menu.add_command(label="Config neu laden", command=self.reload_config)
        menu_bar.add_cascade(label="System", menu=system_menu)

        investigation_menu = Menu(menu_bar, tearoff=False)
        investigation_menu.add_command(
            label="Punkte markieren...",
            command=self.investigation_marking_dialog,
        )
        menu_bar.add_cascade(label="Untersuchungen", menu=investigation_menu)

        view_menu = Menu(menu_bar, tearoff=False)
        view_menu.add_command(label="Karte aktualisieren", command=lambda: self.refresh_points(keep_map_view=True))
        menu_bar.add_cascade(label="Ansicht", menu=view_menu)

        self.configure(menu=menu_bar)

    def _bind_hotkeys(self) -> None:
        """Registriert globale Tastenkombinationen für häufige Systembefehle."""
        self.bind_all("<Control-i>", lambda event: self._run_hotkey(event, self.initialize_system))
        self.bind_all("<Control-I>", lambda event: self._run_hotkey(event, self.initialize_system))
        self.bind_all("<Control-s>", lambda event: self._run_hotkey(event, self.save_project))
        self.bind_all("<Control-S>", lambda event: self._run_hotkey(event, self.save_project))
        self.bind_all("<Control-t>", lambda event: self._run_hotkey(event, self.start_transformation))
        self.bind_all("<Control-T>", lambda event: self._run_hotkey(event, self.start_transformation))
        self.bind_all("<Control-k>", lambda event: self._run_hotkey(event, self.offset_calibration))
        self.bind_all("<Control-K>", lambda event: self._run_hotkey(event, self.offset_calibration))
        self.bind_all("<Control-h>", lambda event: self._run_hotkey(event, self.calibrate_marker_height))
        self.bind_all("<Control-H>", lambda event: self._run_hotkey(event, self.calibrate_marker_height))
        self.bind_all("<Control-a>", lambda event: self._run_hotkey(event, self.mark_points_dialog))
        self.bind_all("<Control-A>", lambda event: self._run_hotkey(event, self.mark_points_dialog))

    def _run_hotkey(self, event: tk.Event | None, command: Any) -> str:
        if self._hotkeys_should_ignore(event):
            return ""
        try:
            command()
        except Exception as exc:
            self.log(f"Hotkey-Befehl fehlgeschlagen: {exc}")
            messagebox.showerror("Hotkey", str(exc), parent=self)
        return "break"

    def _hotkeys_should_ignore(self, event: tk.Event | None) -> bool:
        """Verhindert Hotkeys in Eingabefeldern und während modaler Dialoge."""
        if self._has_open_child_toplevel():
            return True

        widget = getattr(event, "widget", None) if event is not None else None
        if widget is None:
            try:
                widget = self.focus_get()
            except Exception:
                widget = None

        if widget is None:
            return False

        try:
            widget_class = str(widget.winfo_class())
        except Exception:
            widget_class = ""

        ignored_classes = {
            "Entry",
            "TEntry",
            "Text",
            "Spinbox",
            "TSpinbox",
            "Combobox",
            "TCombobox",
        }
        return widget_class in ignored_classes

    def _has_open_child_toplevel(self) -> bool:
        for child in self.winfo_children():
            try:
                if isinstance(child, tk.Toplevel) and child.winfo_exists():
                    return True
            except Exception:
                pass
        return False

    def _build_main_area(self) -> None:
        main = ctk.CTkFrame(
            self,
            fg_color=self.COLOR_BG,
            corner_radius=0,
        )
        main.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

        main.grid_columnconfigure(0, weight=0)
        main.grid_columnconfigure(1, weight=1)
        main.grid_columnconfigure(2, weight=0)
        main.grid_rowconfigure(0, weight=1)

        self._build_point_list_panel(main)
        self._build_map_panel(main)
        self._build_right_panel(main)

    def _panel(self, parent: Any) -> ctk.CTkFrame:
        return ctk.CTkFrame(
            parent,
            fg_color=self.COLOR_PANEL,
            border_width=1,
            border_color=self.COLOR_BORDER,
            corner_radius=0,
        )

    def _section_title(self, parent: Any, text: str, row: int) -> None:
        ctk.CTkLabel(
            parent,
            text=text,
            text_color=self.COLOR_TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            anchor="w",
        ).grid(row=row, column=0, columnspan=3, padx=10, pady=(8, 3), sticky="ew")

    def _build_point_list_panel(self, parent: ctk.CTkFrame) -> None:
        panel = self._panel(parent)
        panel.grid(row=0, column=0, padx=(0, 8), pady=0, sticky="nsew")
        panel.grid_rowconfigure(2, weight=1)
        panel.grid_columnconfigure(0, weight=1)
        panel.configure(width=360)
        panel.grid_propagate(False)

        ctk.CTkLabel(
            panel,
            text="Punktliste",
            text_color=self.COLOR_TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=16, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=12, pady=(12, 4), sticky="ew")

        self.lbl_point_count = ctk.CTkLabel(panel, text="0 Punkte", text_color=self.COLOR_MUTED, anchor="w")
        self.lbl_point_count.grid(row=1, column=0, padx=12, pady=(0, 8), sticky="ew")

        list_container = tk.Frame(
            panel,
            bg=self.COLOR_PANEL_ALT,
            highlightthickness=1,
            highlightbackground=self.COLOR_BORDER,
            bd=0,
        )
        list_container.grid(row=2, column=0, padx=12, pady=8, sticky="nsew")
        list_container.grid_rowconfigure(0, weight=1)
        list_container.grid_columnconfigure(0, weight=1)

        self.point_tree = ttk.Treeview(
            list_container,
            columns=("name", "status", "shape", "remark"),
            show="headings",
            selectmode="browse",
            height=18,
            style="Operator.Treeview",
        )
        self.point_tree.heading("name", text="Punkt")
        self.point_tree.heading("status", text="Status")
        self.point_tree.heading("shape", text="Typ")
        self.point_tree.heading("remark", text="Bemerkung")

        self.point_tree.column("name", width=70, minwidth=55, stretch=False, anchor="w")
        self.point_tree.column("status", width=82, minwidth=70, stretch=False, anchor="w")
        self.point_tree.column("shape", width=62, minwidth=48, stretch=False, anchor="center")
        self.point_tree.column("remark", width=120, minwidth=80, stretch=True, anchor="w")

        self.point_tree.grid(row=0, column=0, sticky="nsew")
        self.point_tree.bind("<<TreeviewSelect>>", self.on_point_tree_selected)
        self.point_tree.bind("<Double-1>", self.on_point_tree_double_click)

        scrollbar = ttk.Scrollbar(list_container, orient="vertical", command=self.point_tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.point_tree.configure(yscrollcommand=scrollbar.set)

        details_frame = tk.Frame(
            panel,
            bg=self.COLOR_PANEL,
            highlightthickness=1,
            highlightbackground=self.COLOR_BORDER,
            bd=0,
        )
        details_frame.grid(row=3, column=0, padx=12, pady=(6, 12), sticky="ew")
        details_frame.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            details_frame,
            text="Ausgewählter Punkt",
            text_color=self.COLOR_TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=8, pady=(7, 2), sticky="ew")

        self.point_detail_body = tk.Frame(
            details_frame,
            bg=self.COLOR_PANEL,
            highlightthickness=0,
            bd=0,
        )
        self.point_detail_body.grid(row=1, column=0, padx=8, pady=(0, 8), sticky="ew")
        self.point_detail_body.grid_columnconfigure(0, weight=0, minsize=92)
        self.point_detail_body.grid_columnconfigure(1, weight=1)

        self.point_detail_value_labels: dict[str, ctk.CTkLabel] = {}
        detail_rows = [
            ("name", "Punktnummer:"),
            ("coordinates", "Koordinaten:"),
            ("status", "Status:"),
            ("marker", "Markierung:"),
            ("remark", "Bemerkung:"),
        ]

        for detail_row, (key, label_text) in enumerate(detail_rows):
            ctk.CTkLabel(
                self.point_detail_body,
                text=label_text,
                text_color=self.COLOR_TEXT,
                anchor="w",
                justify="left",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            ).grid(row=detail_row, column=0, padx=(0, 10), pady=0, sticky="w")

            value_label = ctk.CTkLabel(
                self.point_detail_body,
                text="-",
                text_color=self.COLOR_TEXT,
                anchor="w",
                justify="left",
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
                wraplength=235,
            )
            value_label.grid(row=detail_row, column=1, padx=0, pady=0, sticky="ew")
            self.point_detail_value_labels[key] = value_label

    def _build_map_panel(self, parent: ctk.CTkFrame) -> None:
        panel = self._panel(parent)
        panel.grid(row=0, column=1, padx=8, pady=0, sticky="nsew")
        panel.grid_rowconfigure(0, weight=1)
        panel.grid_columnconfigure(0, weight=1)

        # In der Operator-Oberfläche bleibt der Kartenbereich bewusst ruhig:
        # keine zusaetzliche Überschrift und keine zweite Auswahl-Anzeige,
        # da diese Informationen bereits in der Punktliste stehen.
        self.lbl_selected_point = None

        self.map_view = OperatorMapView(panel, on_point_selected=self.select_point_by_name)
        self.map_view.grid(row=0, column=0, padx=10, pady=10, sticky="nsew")

    def _build_right_panel(self, parent: ctk.CTkFrame) -> None:
        panel = self._panel(parent)
        panel.grid(row=0, column=2, padx=(8, 0), pady=0, sticky="nsew")
        panel.grid_columnconfigure(0, weight=1)
        panel.grid_rowconfigure(2, weight=1)
        panel.configure(width=330)
        panel.grid_propagate(False)

        self.status_indicators: dict[str, ctk.CTkLabel] = {}
        self.status_text_labels: dict[str, ctk.CTkLabel] = {}
        self.live_value_labels: dict[str, ctk.CTkLabel] = {}

        components = self._status_card(panel, title="Komponenten", row=0)
        self._add_status_row(components, row=0, key="xyz", label="XYZ-Roboter")
        self._add_status_row(components, row=1, key="tracker", label="Lasertracker")
        self._add_status_row(components, row=2, key="gyro", label="Murata SCH16T")
        self._add_status_row(components, row=3, key="drehmotor", label="Drehmotor / GYEMS")

        system = self._status_card(panel, title="Systemzustände", row=1)
        self._add_status_row(system, row=0, key="homing", label="Homing")
        self._add_status_row(system, row=1, key="trafo", label="Transformation")
        self._add_status_row(system, row=2, key="trackerdaten", label="Trackerdaten")
        self._add_status_row(system, row=3, key="arn", label="Reflektornachf.")

        live = self._scrollable_status_card(panel, title="Live-Werte", row=2)
        self._add_live_section_label(live, row=0, text="XYZ-Roboter")
        self._add_live_value_row(live, row=1, key="xyz_x", label="X")
        self._add_live_value_row(live, row=2, key="xyz_y", label="Y")
        self._add_live_value_row(live, row=3, key="xyz_z", label="Z")

        self._add_live_section_label(live, row=4, text="Lasertracker")
        self._add_tracker_live_table(live, start_row=5)

        self._add_live_section_label(live, row=10, text="Murata SCH16T")
        self._add_live_value_row(live, row=11, key="gyro_angle", label="Winkel")
        self._add_live_value_row(live, row=12, key="gyro_orientation_lt", label="Orientierung LT")
        self._add_live_value_row(live, row=13, key="gyro_drift", label="Drift")

        self._add_live_section_label(live, row=14, text="Reflektornachführung")
        self._add_live_value_row(live, row=15, key="arn_distance", label="Distanz LT")
        self._add_live_value_row(live, row=16, key="arn_speed_cmd", label="Speed")

    def _scrollable_status_card(self, parent: ctk.CTkFrame, *, title: str, row: int) -> tk.Frame:
        """Statuskarte mit vertikaler Scrollleiste für kleine Bildschirmhöhen."""

        card = tk.Frame(
            parent,
            bg=self.COLOR_PANEL,
            highlightthickness=1,
            highlightbackground=self.COLOR_BORDER,
            bd=0,
        )
        card.grid(row=row, column=0, padx=12, pady=(6, 6), sticky="nsew")
        card.grid_rowconfigure(1, weight=1)
        card.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            card,
            text=title,
            text_color=self.COLOR_TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, columnspan=2, padx=10, pady=(8, 5), sticky="ew")

        canvas = tk.Canvas(
            card,
            bg=self.COLOR_PANEL,
            highlightthickness=0,
            bd=0,
        )
        scrollbar = ttk.Scrollbar(card, orient="vertical", command=canvas.yview)
        canvas.configure(yscrollcommand=scrollbar.set)
        canvas.grid(row=1, column=0, padx=(10, 0), pady=(0, 9), sticky="nsew")
        scrollbar.grid(row=1, column=1, padx=(2, 7), pady=(0, 9), sticky="ns")

        content = tk.Frame(canvas, bg=self.COLOR_PANEL, highlightthickness=0, bd=0)
        content.grid_columnconfigure(0, weight=0, minsize=24)
        content.grid_columnconfigure(1, weight=1)
        content.grid_columnconfigure(2, weight=0, minsize=105)
        content_window = canvas.create_window((0, 0), window=content, anchor="nw")

        def update_scroll_region(_event: tk.Event | None = None) -> None:
            canvas.configure(scrollregion=canvas.bbox("all"))

        def fit_content_width(event: tk.Event) -> None:
            canvas.itemconfigure(content_window, width=max(int(event.width), 1))

        content.bind("<Configure>", update_scroll_region)
        canvas.bind("<Configure>", fit_content_width)
        return content

    def _status_card(
            self,
            parent: ctk.CTkFrame,
            *,
            title: str,
            row: int,
            sticky: str = "ew",
    ) -> tk.Frame:
        card = tk.Frame(
            parent,
            bg=self.COLOR_PANEL,
            highlightthickness=1,
            highlightbackground=self.COLOR_BORDER,
            bd=0,
        )
        card.grid(row=row, column=0, padx=12, pady=(8 if row == 0 else 6, 6), sticky=sticky)
        card.grid_columnconfigure(1, weight=1)
        card.grid_columnconfigure(2, weight=0)

        ctk.CTkLabel(
            card,
            text=title,
            text_color=self.COLOR_TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=15, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, columnspan=3, padx=10, pady=(8, 5), sticky="ew")

        content = tk.Frame(card, bg=self.COLOR_PANEL, highlightthickness=0, bd=0)
        content.grid(row=1, column=0, columnspan=3, padx=10, pady=(0, 9), sticky="nsew")
        content.grid_columnconfigure(0, weight=0, minsize=24)
        content.grid_columnconfigure(1, weight=1)
        content.grid_columnconfigure(2, weight=0, minsize=105)
        return content

    def _add_status_row(self, parent: tk.Frame, row: int, key: str, label: str) -> None:
        indicator = ctk.CTkLabel(
            parent,
            text="●",
            text_color="#9e9e9e",
            width=20,
            height=20,
            font=ctk.CTkFont(family=FONT_FAMILY, size=18, weight="bold"),
        )
        indicator.grid(row=row, column=0, padx=(0, 6), pady=1, sticky="w")

        ctk.CTkLabel(
            parent,
            text=label,
            text_color=self.COLOR_TEXT,
            anchor="w",
            height=20,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
        ).grid(row=row, column=1, padx=(0, 8), pady=1, sticky="ew")

        value = ctk.CTkLabel(
            parent,
            text="-",
            text_color=self.COLOR_MUTED,
            anchor="e",
            height=20,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13),
        )
        value.grid(row=row, column=2, padx=0, pady=1, sticky="e")

        self.status_indicators[key] = indicator
        self.status_text_labels[key] = value

    def _add_live_section_label(self, parent: tk.Frame, row: int, text: str) -> None:
        ctk.CTkLabel(
            parent,
            text=text,
            text_color=self.COLOR_TEXT,
            anchor="w",
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
        ).grid(row=row, column=0, columnspan=3, padx=0, pady=(7 if row else 0, 2), sticky="ew")

    def _add_live_value_row(self, parent: tk.Frame, row: int, key: str, label: str) -> None:
        ctk.CTkLabel(
            parent,
            text=label,
            text_color=self.COLOR_TEXT,
            anchor="w",
            height=19,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
        ).grid(row=row, column=0, padx=(0, 8), pady=0, sticky="w")

        value = ctk.CTkLabel(
            parent,
            text="-",
            text_color=self.COLOR_TEXT,
            anchor="w",
            height=19,
            font=ctk.CTkFont(family="Consolas", size=12),
        )
        value.grid(row=row, column=1, columnspan=2, padx=0, pady=0, sticky="ew")
        self.live_value_labels[key] = value

    def _add_tracker_live_table(self, parent: tk.Frame, start_row: int) -> None:
        parent.grid_columnconfigure(1, weight=1)
        parent.grid_columnconfigure(2, weight=1)

        ctk.CTkLabel(
            parent,
            text="",
            text_color=self.COLOR_TEXT,
            anchor="w",
            height=19,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12),
        ).grid(row=start_row, column=0, padx=(0, 8), pady=0, sticky="w")

        ctk.CTkLabel(
            parent,
            text="Messung",
            text_color=self.COLOR_TEXT,
            anchor="w",
            height=19,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
        ).grid(row=start_row, column=1, padx=(0, 12), pady=0, sticky="ew")

        ctk.CTkLabel(
            parent,
            text="Station",
            text_color=self.COLOR_TEXT,
            anchor="w",
            height=19,
            font=ctk.CTkFont(family=FONT_FAMILY, size=12, weight="bold"),
        ).grid(row=start_row, column=2, padx=0, pady=0, sticky="ew")

        for offset, axis in enumerate(("X", "Y", "Z"), start=1):
            ctk.CTkLabel(
                parent,
                text=axis,
                text_color=self.COLOR_TEXT,
                anchor="w",
                height=19,
                font=ctk.CTkFont(family=FONT_FAMILY, size=12),
            ).grid(row=start_row + offset, column=0, padx=(0, 8), pady=0, sticky="w")

            measurement_value = ctk.CTkLabel(
                parent,
                text="-",
                text_color=self.COLOR_TEXT,
                anchor="w",
                height=19,
                font=ctk.CTkFont(family="Consolas", size=12),
            )
            measurement_value.grid(row=start_row + offset, column=1, padx=(0, 12), pady=0, sticky="ew")
            self.live_value_labels[f"tracker_measurement_{axis.lower()}"] = measurement_value

            station_value = ctk.CTkLabel(
                parent,
                text="-",
                text_color=self.COLOR_TEXT,
                anchor="w",
                height=19,
                font=ctk.CTkFont(family="Consolas", size=12),
            )
            station_value.grid(row=start_row + offset, column=2, padx=0, pady=0, sticky="ew")
            self.live_value_labels[f"tracker_station_{axis.lower()}"] = station_value

    def _build_action_bar(self) -> None:
        bar = ctk.CTkFrame(
            self,
            fg_color="#e9e9e9",
            border_width=1,
            border_color=self.COLOR_BORDER,
            corner_radius=0,
        )
        bar.grid(row=1, column=0, padx=10, pady=(0, 10), sticky="ew")
        bar.grid_columnconfigure(0, weight=0)
        bar.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(
            bar,
            text="Aktuelle Aktion:",
            text_color=self.COLOR_TEXT,
            font=ctk.CTkFont(family=FONT_FAMILY, size=13, weight="bold"),
            anchor="w",
        ).grid(row=0, column=0, padx=(10, 6), pady=6, sticky="w")

        self.lbl_current_action = ctk.CTkLabel(
            bar,
            text="Bereit.",
            text_color=self.COLOR_TEXT,
            anchor="w",
        )
        self.lbl_current_action.grid(row=0, column=1, padx=(0, 10), pady=6, sticky="ew")

    # --------------------------------------------------
    # Datei
    # --------------------------------------------------

    def _autosave_checkpoint(
            self,
            reason: str,
            in_progress_point: str | None = None,
            *,
            clean_shutdown: bool = False,
    ) -> None:
        if self.autosave_manager is None or self._autosave_suspended:
            return

        try:
            self.autosave_manager.save(
                points=self.points,
                status=self._build_project_status(),
                config=CONFIG,
                project_path=self.project_path,
                selected_point_name=self.selected_point_name,
                reason=reason,
                clean_shutdown=clean_shutdown,
                in_progress_point=in_progress_point,
            )
        except Exception as exc:
            self.log(f"WARNUNG: Sitzungs-Autosave fehlgeschlagen: {exc}")

    def _replace_autosave_session(self, reason: str) -> None:
        if self.autosave_manager is None:
            return
        if self._autosave_suspended:
            self.autosave_manager.discard()
        self._autosave_suspended = False
        self._autosave_checkpoint(reason)

    def _offer_autosave_recovery(self) -> None:
        if self.autosave_manager is None:
            return

        try:
            recovery = self.autosave_manager.load_recovery(point_class=StakeoutPoint)
        except Exception as exc:
            self.log(f"Autosave konnte nicht geprüft werden: {exc}")
            return

        if recovery is None:
            return

        metadata = recovery.metadata
        marked_count = sum(bool(getattr(point, "marked", False)) for point in recovery.points)
        uncertain_count = sum(
            str(getattr(point, "marking_state", "")) in {"in_progress", "uncertain"}
            for point in recovery.points
        )
        project_value = metadata.get("project_path")
        project_label = Path(str(project_value)).name if project_value else "Nicht gespeichertes Projekt"
        updated_at = str(metadata.get("updated_at", "unbekannt"))

        choice = self._ask_autosave_recovery(
            project_label=project_label,
            updated_at=updated_at,
            point_count=len(recovery.points),
            marked_count=marked_count,
            uncertain_count=uncertain_count,
            used_backup=bool(recovery.used_backup),
        )

        if choice == "discard":
            self.autosave_manager.discard()
            self.log("Nicht abgeschlossene Autosave-Sitzung wurde verworfen.")
            return

        if choice != "restore":
            self._autosave_suspended = True
            self.log("Autosave-Wiederherstellung abgebrochen; vorhandene Datei bleibt geschützt.")
            return

        for point in recovery.points:
            if str(getattr(point, "marking_state", "")) == "in_progress":
                try:
                    point.marking_state = "uncertain"
                    point.marking_state_updated_at = datetime.now().isoformat(timespec="seconds")
                    point.marking_error = "Programm wurde während der Markierung beendet."
                except Exception:
                    pass

        self.points = recovery.points
        selected_name = metadata.get("selected_point_name")
        self.selected_point_name = (
            str(selected_name)
            if selected_name and any(point.name == str(selected_name) for point in self.points)
            else (self.points[0].name if self.points else None)
        )
        self.project_path = Path(str(project_value)) if project_value else None
        self._autosave_suspended = False
        self._invalidate_project_transformation(
            "Autosave wiederhergestellt; Transformation muss neu bestimmt werden."
        )
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self._update_window_title()
        self._autosave_checkpoint("Autosave-Sitzung wiederhergestellt")

        source_text = "Backup-Autosave" if recovery.used_backup else "Autosave"
        self.log(
            f"{source_text} wiederhergestellt: {len(self.points)} Punkte, "
            f"davon {marked_count} markiert und {uncertain_count} mit unklarem Status."
        )
        self.set_current_action("Sitzung wiederhergestellt. Homing und Transformation erneut durchführen.")
        messagebox.showinfo(
            "Sitzung wiederhergestellt",
            "Die Punkt- und Ergebnisdaten wurden wiederhergestellt.\n\n"
            "Aus Sicherheitsgründen sind Homing und Transformation erneut durchzuführen.\n"
            "Punkte mit unklarem Status müssen vor dem erneuten Markieren geprüft werden.",
            parent=self,
        )

    def _ask_autosave_recovery(
            self,
            *,
            project_label: str,
            updated_at: str,
            point_count: int,
            marked_count: int,
            uncertain_count: int,
            used_backup: bool,
    ) -> str:
        result = {"choice": "cancel"}
        dialog = tk.Toplevel(self)
        dialog.title("Nicht abgeschlossene Sitzung gefunden")
        dialog.transient(self)
        dialog.resizable(False, False)
        dialog.grab_set()

        source_hint = "\nDie Hauptdatei war nicht lesbar; es wird das Backup angeboten." if used_backup else ""
        text = (
            "Mower Operator wurde zuvor nicht ordnungsgemäß beendet.\n\n"
            f"Projekt: {project_label}\n"
            f"Autosave: {updated_at}\n"
            f"Punkte: {point_count}, davon markiert: {marked_count}\n"
            f"Status unklar: {uncertain_count}"
            f"{source_hint}\n\n"
            "Soll die Sitzung wiederhergestellt werden?"
        )

        frame = ttk.Frame(dialog, padding=18)
        frame.grid(row=0, column=0, sticky="nsew")
        ttk.Label(frame, text=text, justify="left", wraplength=540).grid(
            row=0, column=0, columnspan=3, pady=(0, 18), sticky="w"
        )

        def finish(choice: str) -> None:
            result["choice"] = choice
            dialog.destroy()

        ttk.Button(
            frame,
            text="Sitzung wiederherstellen",
            command=lambda: finish("restore"),
        ).grid(row=1, column=0, padx=(0, 6), sticky="ew")
        ttk.Button(
            frame,
            text="Autosave verwerfen",
            command=lambda: finish("discard"),
        ).grid(row=1, column=1, padx=6, sticky="ew")
        ttk.Button(
            frame,
            text="Abbrechen",
            command=lambda: finish("cancel"),
        ).grid(row=1, column=2, padx=(6, 0), sticky="ew")

        dialog.protocol("WM_DELETE_WINDOW", lambda: finish("cancel"))
        dialog.update_idletasks()
        x = self.winfo_rootx() + max((self.winfo_width() - dialog.winfo_width()) // 2, 0)
        y = self.winfo_rooty() + max((self.winfo_height() - dialog.winfo_height()) // 2, 0)
        dialog.geometry(f"+{x}+{y}")
        self.wait_window(dialog)
        return str(result["choice"])

    def new_project_dialog(self) -> None:
        if not self._confirm_replace_current_project("Neues Projekt"):
            self.set_current_action("Neues Projekt abgebrochen.")
            return

        count = len(self.points)
        self.points = []
        self.selected_point_name = None
        self.project_path = None
        self._invalidate_project_transformation("Neues Projekt angelegt.")
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self._update_window_title()
        self._replace_autosave_session("Neues Projekt angelegt")
        self.log(f"Neues Projekt angelegt: {count} Punkt(e) entfernt.")
        self.set_current_action("Neues Projekt angelegt.")

    def load_project_dialog(self) -> None:
        if load_project_file is None:
            messagebox.showerror(
                "Projekt laden",
                "Projekt-Ladefunktion ist nicht verfügbar.",
                parent=self,
            )
            return

        if not self._confirm_replace_current_project("Projekt laden"):
            self.set_current_action("Projekt laden abgebrochen.")
            return

        file_path = filedialog.askopenfilename(
            title="Projekt laden",
            initialdir=str(get_configured_directory("projects_dir", "data/projekte")),
            filetypes=[
                ("Mower-II-Projekt", "*.mower.json"),
                ("JSON-Dateien", "*.json"),
                ("Alle Dateien", "*.*"),
            ],
        )

        if not file_path:
            self.set_current_action("Bereit.")
            return

        try:
            points, project_data = load_project_file(
                path=file_path,
                point_class=StakeoutPoint,
            )
        except Exception as exc:
            self.log(f"FEHLER beim Laden des Projekts: {exc}")
            messagebox.showerror("Projekt laden", str(exc), parent=self)
            self.set_current_action("Fehler beim Laden des Projekts.")
            return

        self.points = points
        self.selected_point_name = self.points[0].name if self.points else None
        self.project_path = Path(file_path)
        self._invalidate_project_transformation("Projekt wurde geladen; Transformation muss neu bestimmt werden.")
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self._update_window_title()
        self._replace_autosave_session("Projekt geladen")

        saved_at = str(project_data.get("saved_at", ""))
        suffix = f" ({saved_at})" if saved_at else ""
        self.log(f"Projekt geladen: {file_path}{suffix}")
        self.set_current_action("Projekt geladen. Transformation neu bestimmen.")


    def show_point_viewer(self) -> None:
        if show_point_viewer_dialog is None:
            self.log("Punktviewer ist nicht verfügbar.")
            messagebox.showerror(
                "Punktviewer",
                "Der Punktviewer ist nicht verfügbar.",
                parent=self,
            )
            return

        try:
            show_point_viewer_dialog(
                parent=self,
                points=self.points,
                on_refresh=self._on_project_points_edited,
            )
            self.log("Punktviewer geöffnet.")
            self.set_current_action("Punktviewer geöffnet.")
        except Exception as exc:
            self.log(f"Punktviewer konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Punktviewer", str(exc), parent=self)
            self.set_current_action("Punktviewer konnte nicht gestartet werden.")

    def load_points_dialog(self) -> None:
        self.set_current_action("Punktdatei wird geladen...")
        file_path = filedialog.askopenfilename(
            title="Punktdatei importieren",
            initialdir=str(get_configured_directory("measurement_plans_dir", "data/punktdateien")),
            filetypes=[
                ("Punktdateien", "*.txt *.csv"),
                ("Textdateien", "*.txt"),
                ("CSV-Dateien", "*.csv"),
                ("Alle Dateien", "*.*"),
            ],
        )

        if not file_path:
            self.set_current_action("Bereit.")
            return

        try:
            self.points = load_points_from_txt(file_path)
        except Exception as exc:
            self.log(f"FEHLER beim Laden der Punktdatei: {exc}")
            messagebox.showerror("Punktdatei", str(exc), parent=self)
            self.set_current_action("Fehler beim Laden der Punktdatei.")
            return

        self.selected_point_name = self.points[0].name if self.points else None
        self.project_path = None
        # Punktimport verändert nur die Punktliste.
        # Die Wagenpose/Transformation bleibt gültig, da die Geometrie des
        # Systems dadurch nicht verändert wird.
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self._update_window_title()
        self._replace_autosave_session("Punktdatei importiert")
        self.log(f"Punktdatei importiert: {file_path}. Transformation unverändert.")
        self.set_current_action("Punktdatei importiert. Transformation unverändert.")

    def load_points_flexible_dialog(self) -> None:
        if show_free_point_import_dialog is None:
            self.log("Freier Import ist nicht verfügbar.")
            messagebox.showerror(
                "Freier Import",
                "Der freie Punktimport ist nicht verfügbar. Details stehen im Startprotokoll.",
                parent=self,
            )
            return

        self.set_current_action("Datei für freien Import auswählen...")
        file_path = filedialog.askopenfilename(
            title="Freier Import",
            initialdir=str(get_configured_directory("measurement_plans_dir", "data/punktdateien")),
            filetypes=[
                ("Text- und CSV-Dateien", "*.txt *.csv *.dat *.xyz"),
                ("Textdateien", "*.txt"),
                ("CSV-Dateien", "*.csv"),
                ("Alle Dateien", "*.*"),
            ],
        )
        if not file_path:
            self.set_current_action("Bereit.")
            return

        try:
            imported_points = show_free_point_import_dialog(self, file_path)
        except Exception as exc:
            self.log(f"FEHLER beim freien Punktimport: {exc}")
            messagebox.showerror("Freier Import", str(exc), parent=self)
            self.set_current_action("Fehler beim freien Punktimport.")
            return

        if imported_points is None:
            self.set_current_action("Freier Import abgebrochen.")
            return

        self.points = imported_points
        self.selected_point_name = self.points[0].name if self.points else None
        self.project_path = None
        # Wie beim Standardimport wird nur die Punktliste ersetzt. Eine bereits
        # bestimmte Wagenpose/Transformation bleibt deshalb gültig.
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self._update_window_title()
        self._replace_autosave_session("Freier Punktimport")
        self.log(
            f"Freier Punktimport abgeschlossen: {file_path} "
            f"({len(self.points)} Punkt(e)). Transformation unverändert."
        )
        self.set_current_action(
            f"{len(self.points)} Punkt(e) frei importiert. Transformation unverändert."
        )

    def clear_points_dialog(self) -> None:
        if not self.points:
            self.log("Punkte löschen: keine Punkte geladen.")
            self.set_current_action("Keine Punkte geladen.")
            return

        confirmed = messagebox.askyesno(
            "Punkte löschen",
            "Punkte wirklich löschen?\n\nDie aktuelle Transformation bleibt unverändert.",
            parent=self,
        )

        if not confirmed:
            self.set_current_action("Punkte löschen abgebrochen.")
            return

        count = len(self.points)
        self.points = []
        self.selected_point_name = None
        # Das Loeschen der Punktliste verändert nicht die Systemgeometrie.
        # Transformation, Wagenanzeige und ARN-Zustand bleiben daher erhalten.
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self._replace_autosave_session("Punktliste gelöscht")
        self.log(f"Punktliste gelöscht: {count} Punkt(e) entfernt. Transformation unverändert.")
        self.set_current_action("Punktliste gelöscht. Transformation unverändert.")

    def save_project(self) -> None:
        if self.project_path is None:
            self.save_project_as()
            return
        self._write_project_file(self.project_path)

    def save_project_as(self) -> None:
        file_path = filedialog.asksaveasfilename(
            title="Projekt speichern unter",
            initialdir=str(get_configured_directory("projects_dir", "data/projekte")),
            defaultextension=".mower.json",
            filetypes=[
                ("Mower-II-Projekt", "*.mower.json"),
                ("JSON-Dateien", "*.json"),
                ("Alle Dateien", "*.*"),
            ],
        )
        if not file_path:
            return
        path = Path(file_path)
        if path.suffix.lower() == ".json" and not path.name.endswith(".mower.json"):
            # Normale JSON-Dateien bleiben erlaubt, bevorzugt ist aber *.mower.json.
            pass
        self.project_path = path
        self._write_project_file(self.project_path)
        self._update_window_title()

    def _write_project_file(self, path: Path) -> None:
        self.set_current_action("Projekt wird gespeichert...")

        if save_project_file is None:
            messagebox.showerror(
                "Projekt speichern",
                "Projekt-Speicherfunktion ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Projekt konnte nicht gespeichert werden.")
            return

        try:
            save_project_file(
                path=path,
                points=self.points,
                status=self._build_project_status(),
                config=CONFIG,
            )
        except Exception as exc:
            self.log(f"FEHLER beim Speichern des Projekts: {exc}")
            messagebox.showerror("Projekt speichern", str(exc), parent=self)
            self.set_current_action("Projekt konnte nicht gespeichert werden.")
            return

        self.log(f"Projekt gespeichert: {path}")
        self._autosave_checkpoint("Projekt manuell gespeichert")
        self.set_current_action("Projekt gespeichert.")

    def _on_project_points_edited(self) -> None:
        self.refresh_points(keep_map_view=True)
        self._autosave_checkpoint("Punktdaten bearbeitet")

    def export_points_txt_dialog(self) -> None:
        self._export_txt_dialog(full_export=False)

    def export_project_txt_dialog(self) -> None:
        self._export_txt_dialog(full_export=True)

    def _export_txt_dialog(self, *, full_export: bool) -> None:
        export_function = export_project_txt if full_export else export_points_txt
        dialog_title = "Full Export" if full_export else "Export"
        if export_function is None:
            messagebox.showerror(
                dialog_title,
                "TXT-Exportfunktion ist nicht verfügbar.",
                parent=self,
            )
            return

        suffix = "full_export" if full_export else "export"
        default_name = f"mower_{suffix}.txt"
        if self.project_path is not None:
            default_name = f"{self.project_path.stem}_{suffix}.txt"

        file_path = filedialog.asksaveasfilename(
            title=dialog_title,
            initialdir=str(get_configured_directory("exports_dir", "data/export")),
            initialfile=default_name,
            defaultextension=".txt",
            filetypes=[
                ("Textdatei", "*.txt"),
                ("Alle Dateien", "*.*"),
            ],
        )
        if not file_path:
            return

        try:
            export_kwargs = {
                "path": file_path,
                "points": self.points,
                "project_path": self.project_path,
            }
            if full_export:
                export_kwargs.update(
                    status=self._build_project_status(),
                    config=CONFIG,
                )
            export_function(**export_kwargs)
        except Exception as exc:
            self.log(f"FEHLER beim Exportieren der Daten: {exc}")
            messagebox.showerror(dialog_title, str(exc), parent=self)
            self.set_current_action("Datenexport fehlgeschlagen.")
            return

        self.log(f"Daten exportiert: {file_path}")
        self.set_current_action("Daten exportiert.")

    def _confirm_replace_current_project(self, title: str) -> bool:
        if not self.points and self.project_path is None:
            return True

        return messagebox.askyesno(
            title,
            "Das aktuelle Projekt wird ersetzt.\n\nVorher bei Bedarf speichern. Fortfahren?",
            parent=self,
        )

    def _invalidate_project_transformation(self, reason: str) -> None:
        try:
            if self.trafo_manager is not None and hasattr(self.trafo_manager, "invalidate"):
                self.trafo_manager.invalidate(reason)
        except Exception as exc:
            self.log(f"Transformation konnte nicht über TrafoManager invalidiert werden: {exc}")

        self.trafo_valid = False
        self.gyro_lt_reference_orientation_deg = None
        self.gyro_reference_angle_deg = None

    def _update_window_title(self) -> None:
        if self.project_path is None:
            self.title("Mower II - Abstecksystem")
        else:
            self.title(f"Mower II - Abstecksystem - {self.project_path.name}")

    def _build_project_status(self) -> dict[str, Any]:
        return {
            "xyz_ready": self.xyz_ready,
            "tracker_ready": self.tracker_ready,
            "drehmotor_ready": self.drehmotor_ready,
            "gyro_ready": self.gyro_ready,
            "homing_done": self.homing_done,
            "trafo_valid": self.trafo_valid,
            "arn_active": self.arn_active,
            "tracker_data_current": self.tracker_data_current,
            "tracker_station_xyz": self.tracker_station_xyz,
            "current_lt_measurement_xyz": self.current_lt_measurement_xyz,
        }

    def open_log_file(self) -> None:
        self.log("Logdatei wird geöffnet.")
        try:
            if hasattr(os, "startfile"):
                os.startfile(self.log_file_path)  # type: ignore[attr-defined]
            else:
                webbrowser.open(self.log_file_path.as_uri())
        except Exception as exc:
            self.log(f"Logdatei konnte nicht geöffnet werden: {exc}")
            messagebox.showerror("Log öffnen", str(exc), parent=self)

    def on_close(self) -> None:
        should_close = messagebox.askyesno(
            "Programm beenden",
            "Programm wirklich beenden?",
            parent=self,
            default=messagebox.NO,
        )
        if not should_close:
            return

        self._autosave_checkpoint(
            "Programm ordnungsgemäß beendet",
            clean_shutdown=True,
        )

        try:
            if self.tracker_receiver is not None and hasattr(self.tracker_receiver, "stop"):
                self.tracker_receiver.stop()
        except Exception:
            pass

        try:
            if self.xyz_worker is not None:
                if hasattr(self.xyz_worker, "stop"):
                    self.xyz_worker.stop()
                elif hasattr(self.xyz_worker, "shutdown"):
                    self.xyz_worker.shutdown()
        except Exception:
            pass

        try:
            if self.gyro_worker is not None and hasattr(self.gyro_worker, "stop"):
                self.gyro_worker.stop()
        except Exception:
            pass

        try:
            if self.gyems_worker is not None:
                self.arn_active = False
                self._send_arn_speed_command(0.0, force=True)
                if hasattr(self.gyems_worker, "stop"):
                    self.gyems_worker.stop()
        except Exception:
            pass

        self.destroy()

    # --------------------------------------------------
    # XYZ
    # --------------------------------------------------

    def _ensure_xyz_worker(self) -> bool:
        """Erzeugt den XYZ-Worker bei Bedarf.

        Passend zur aktuellen Worker-Schnittstelle:
            XYZRobotWorker(on_event=..., on_state_changed=...)
            worker.start()
            worker.send_command(command, **kwargs)
        """
        if self.xyz_worker is not None:
            return True

        if XYZRobotWorker is None:
            self.log("XYZRobotWorker konnte nicht importiert werden.")
            messagebox.showerror(
                "XYZ",
                "XYZRobotWorker konnte nicht importiert werden.",
                parent=self,
            )
            return False

        try:
            self.xyz_worker = XYZRobotWorker(
                on_event=self.on_xyz_event,
                on_state_changed=self.on_xyz_state_changed,
            )

            self.xyz_worker.start()

            self.log("XYZ-Worker initialisiert.")
            return True

        except Exception as exc:
            self.xyz_worker = None
            self.log(f"XYZ-Worker konnte nicht initialisiert werden: {exc}")
            messagebox.showerror("XYZ", str(exc), parent=self)
            return False

    def on_xyz_state_changed(self, state: Any) -> None:
        self.xyz_state = state

        def apply_state() -> None:
            self.xyz_ready = bool(getattr(state, "connected", False))
            self.xyz_connected = self.xyz_ready
            self.homing_done = bool(getattr(state, "homed", False))
            self.update_status()
            self.request_live_map_update()

        self.after(0, apply_state)

    def on_xyz_event(self, event: Any) -> None:
        message = str(getattr(event, "message", event))
        level = str(getattr(getattr(event, "level", ""), "name", getattr(event, "level", "")))

        def apply_event() -> None:
            if level.upper() == "ERROR":
                self.log(f"XYZ FEHLER: {message}")
                self.set_current_action(f"XYZ Fehler: {message}")
            else:
                self.log(f"XYZ: {message}")

                if "Verbindung hergestellt" in message:
                    self.set_current_action("XYZ verbunden.")
                elif "Verbindung getrennt" in message:
                    self.set_current_action("XYZ getrennt.")
                elif "Homing gestartet" in message:
                    self.set_current_action("XYZ-Homing läuft...")
                elif "Homing abgeschlossen" in message:
                    self.set_current_action("XYZ-Homing abgeschlossen.")
                elif message.startswith("Homing ") and message.endswith(" gestartet"):
                    self.set_current_action(f"XYZ-{message}...")
                elif message.startswith("Homing ") and message.endswith(" abgeschlossen"):
                    self.set_current_action(f"XYZ-{message}.")
                elif "Z-Homing vor Transformation gestartet" in message:
                    self.transformation_z_prepare_started = True
                    self.set_current_action("Z-Homing vor Transformation läuft...")
                elif "Z-Vorbereitung fuer Transformation abgeschlossen" in message:
                    self.transformation_z_prepare_started = True
                    self.set_current_action("Z-Achse für Transformation vorbereitet.")
                elif "Position gelesen" in message:
                    self.set_current_action("XYZ-Position gelesen.")

        self.after(0, apply_event)

    def _send_xyz_command(self, command: str, **kwargs: Any) -> bool:
        if not self._ensure_xyz_worker():
            return False

        if self.xyz_worker is None or not hasattr(self.xyz_worker, "send_command"):
            self.log("XYZ-Worker besitzt keine send_command(...)-Schnittstelle.")
            return False

        try:
            self.xyz_worker.send_command(command, **kwargs)
            return True
        except Exception as exc:
            self.log(f"XYZ-Befehl '{command}' konnte nicht gesendet werden: {exc}")
            messagebox.showerror("XYZ", str(exc), parent=self)
            return False

    def connect_xyz(self, parent: tk.Misc | None = None) -> None:
        self.set_current_action("XYZ wird verbunden...")
        dialog_parent = parent if parent is not None else self

        if CONFIG is None:
            messagebox.showerror("XYZ", "CONFIG ist nicht geladen.", parent=dialog_parent)
            self.set_current_action("Fehler: CONFIG nicht geladen.")
            return

        if show_xyz_connect_dialog is None:
            messagebox.showerror(
                "XYZ",
                "XYZ-Connect-Dialog ist nicht verfügbar.",
                parent=dialog_parent,
            )
            self.set_current_action("Fehler: XYZ-Connect-Dialog nicht verfügbar.")
            return

        selected_port = show_xyz_connect_dialog(
            parent=dialog_parent,
            default_port=CONFIG.xyz.port,
            baudrate=CONFIG.xyz.baudrate,
        )

        if not selected_port:
            self.set_current_action("Bereit.")
            return

        self.connect_xyz_with_port(selected_port)


    def connect_xyz_with_port(self, port: str) -> None:
        if CONFIG is None:
            self.set_current_action("Fehler: CONFIG nicht geladen.")
            return

        self.log(f"XYZ verbinden: Port={port}, Baudrate={CONFIG.xyz.baudrate}")
        ok = self._send_xyz_command(
            "connect",
            port=port,
            baudrate=CONFIG.xyz.baudrate,
        )

        if ok:
            self.set_current_action("XYZ-Verbindung wird aufgebaut...")
        else:
            self.set_current_action("XYZ-Verbindung fehlgeschlagen.")

    def disconnect_xyz(self) -> None:
        self.set_current_action("XYZ wird getrennt...")
        ok = self._send_xyz_command("disconnect")

        if ok:
            self.log("XYZ trennen angefordert.")
            self.set_current_action("XYZ-Trennung angefordert.")
        else:
            self.set_current_action("XYZ-Trennung fehlgeschlagen.")

        # UI-Zustand direkt zurücksetzen; falls der Worker danach noch einen
        # State sendet, wird dieser durch on_xyz_state_changed übernommen.
        self.xyz_ready = False
        self.xyz_connected = False
        self.homing_done = False
        self.update_status()

    def home_xyz(self) -> None:
        self.set_current_action("XYZ-Homing wird durchgeführt...")

        if not self.xyz_ready:
            self.log("XYZ-Homing nicht möglich: XYZ ist nicht verbunden.")
            messagebox.showwarning("XYZ Homing", "XYZ ist nicht verbunden.", parent=self)
            self.set_current_action("Homing nicht möglich: XYZ nicht verbunden.")
            return

        ok = self._send_xyz_command("home_all")
        if ok:
            self.log("XYZ Homing angefordert.")
            self.set_current_action("XYZ-Homing läuft...")
        else:
            self.set_current_action("XYZ-Homing konnte nicht gestartet werden.")

    def move_xyz_to_position_dialog(self) -> None:
        self.set_current_action("XYZ bedienen...")

        if show_xyz_manual_move_dialog is None:
            messagebox.showerror(
                "XYZ",
                "XYZ-Bewegungsdialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: XYZ-Bewegungsdialog nicht verfügbar.")
            return

        show_xyz_manual_move_dialog(
            parent=self,
            config=CONFIG,
            xyz_state_getter=lambda: self.xyz_state,
            send_xyz_command=self._send_xyz_command,
            connect_xyz=self.connect_xyz,
            disconnect_xyz=self.disconnect_xyz,
            read_xyz_position=self.read_xyz_position,
            log=self.log,
            set_current_action=self.set_current_action,
        )
        self.set_current_action("Bereit.")

    def read_xyz_position(self) -> None:
        self.set_current_action("XYZ-Position wird gelesen...")

        if not self.xyz_ready:
            self.log("XYZ-Position lesen nicht möglich: XYZ ist nicht verbunden.")
            messagebox.showwarning("XYZ", "XYZ ist nicht verbunden.", parent=self)
            self.set_current_action("XYZ-Position lesen nicht möglich.")
            return

        ok = self._send_xyz_command("read_position")
        if ok:
            self.log("XYZ Position lesen angefordert.")
            self.set_current_action("XYZ-Position wird gelesen...")
        else:
            self.set_current_action("XYZ-Position konnte nicht gelesen werden.")

    # --------------------------------------------------
    # Tracker
    # --------------------------------------------------

    def show_tracker_udp_test(self) -> None:
        if show_tracker_udp_test_dialog is None:
            messagebox.showerror(
                "Tracker UDP-Rohdatentest",
                "Das UDP-Rohdatenfenster konnte nicht geladen werden.",
                parent=self,
            )
            return
        if CONFIG is None:
            messagebox.showerror(
                "Tracker UDP-Rohdatentest",
                "CONFIG ist nicht geladen.",
                parent=self,
            )
            return

        show_tracker_udp_test_dialog(
            parent=self,
            receiver_getter=lambda: self.tracker_receiver,
            configured_port=CONFIG.tracker.udp_port,
        )

    def start_tracker(self) -> None:
        self.set_current_action("Tracker UDP-Empfang wird gestartet...")

        if CONFIG is None:
            messagebox.showerror("Tracker", "CONFIG ist nicht geladen.", parent=self)
            self.set_current_action("Fehler: CONFIG nicht geladen.")
            return

        if LasertrackerReceiver is None:
            messagebox.showerror(
                "Tracker",
                "LasertrackerReceiver konnte nicht importiert werden.",
                parent=self,
            )
            self.set_current_action("Fehler: LasertrackerReceiver nicht verfügbar.")
            return

        if self.tracker_receiver is not None and getattr(self.tracker_receiver, "running", False):
            self.log("Tracker UDP-Empfang läuft bereits.")
            self.set_current_action("Tracker UDP-Empfang läuft bereits.")
            return

        try:
            self.tracker_receiver = LasertrackerReceiver(
                port=CONFIG.tracker.udp_port,
                bind_ip="0.0.0.0",
                stable_threshold_mm=CONFIG.tracker.stable_threshold_mm,
                stable_required_count=CONFIG.tracker.stable_required_count,
                stable_min_duration_s=CONFIG.tracker.stable_min_duration_s,
                on_state_changed=self.on_tracker_state_changed,
                on_log=self.on_tracker_log,
                on_error=self.on_tracker_error,
            )
            self.tracker_receiver.start()

        except Exception as exc:
            self.tracker_receiver = None
            self.tracker_state = None
            self.tracker_ready = False
            self.tracker_started = False
            self.tracker_data_current = False
            self.current_lt_measurement_xyz = None
            self.last_live_reflector_lt_xyz = None
            self.log(f"Tracker UDP-Empfang konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Tracker", str(exc), parent=self)
            self.set_current_action("Tracker UDP-Empfang konnte nicht gestartet werden.")
            self.update_status()
            return

        if self.tracker_receiver is not None and getattr(self.tracker_receiver, "running", False):
            self.tracker_ready = True
            self.tracker_started = True
            self.tracker_data_current = False
            self.log(f"Tracker UDP-Empfang gestartet auf Port {CONFIG.tracker.udp_port}.")
            self.set_current_action("Tracker UDP-Empfang gestartet.")
        else:
            self.tracker_ready = False
            self.tracker_started = False
            self.tracker_data_current = False
            self.current_lt_measurement_xyz = None
            self.last_live_reflector_lt_xyz = None
            self.set_current_action("Tracker UDP-Empfang nicht gestartet.")

        self.update_status()

    def stop_tracker(self) -> None:
        self.set_current_action("Tracker UDP-Empfang wird gestoppt...")

        try:
            if self.tracker_receiver is not None:
                self.tracker_receiver.stop()
        except Exception as exc:
            self.log(f"Tracker UDP-Empfang konnte nicht gestoppt werden: {exc}")

        self.tracker_receiver = None
        self.tracker_state = None

        self.tracker_ready = False
        self.tracker_started = False
        self.tracker_data_current = False
        self.current_lt_measurement_xyz = None
        self.last_live_reflector_lt_xyz = None

        self.log("Tracker UDP-Empfang gestoppt.")
        self.set_current_action("Tracker UDP-Empfang gestoppt.")
        self.update_status()

    def on_tracker_state_changed(self, state: Any) -> None:
        self.tracker_state = state

        def apply_state() -> None:
            receiver_running = (
                self.tracker_receiver is not None
                and getattr(self.tracker_receiver, "running", False)
            )

            self.tracker_ready = bool(receiver_running)
            self.tracker_started = self.tracker_ready

            data_valid = bool(getattr(state, "data_valid", False))
            stale = bool(getattr(state, "stale", True))

            self.tracker_data_current = data_valid and not stale

            x = getattr(state, "x", None)
            y = getattr(state, "y", None)
            z = getattr(state, "z", None)

            if self.tracker_data_current and x is not None and y is not None and z is not None:
                measurement = (float(x), float(y), float(z))
                self.current_lt_measurement_xyz = measurement
                self.last_live_reflector_lt_xyz = measurement
            elif not data_valid:
                self.current_lt_measurement_xyz = None
                # last_live_reflector_lt_xyz bewusst behalten: Bei kurzzeitigem
                # Trackerverlust soll die Karte auf der letzten realen Pose
                # stehen bleiben und nicht auf die Transformationspose springen.

            self.update_status()
            self.request_live_map_update()

        self.after(0, apply_state)

    def on_tracker_log(self, text: str) -> None:
        def apply_log() -> None:
            self.log(f"Tracker: {text}")

            if "UDP Receiver gestartet" in text:
                self.set_current_action("Tracker UDP-Empfang gestartet.")
            elif "UDP-Daten werden empfangen" in text:
                self.set_current_action("Trackerdaten werden empfangen.")
            elif "Messdaten sind aktuell" in text:
                self.set_current_action("Trackerdaten aktuell.")
            elif "Messdaten sind veraltet" in text:
                self.set_current_action("Trackerdaten veraltet.")
            elif "UDP Receiver gestoppt" in text:
                self.set_current_action("Tracker UDP-Empfang gestoppt.")

        self.after(0, apply_log)

    def on_tracker_error(self, text: str) -> None:
        def apply_error() -> None:
            self.log(f"Tracker FEHLER: {text}")
            self.set_current_action(f"Tracker Fehler: {text}")
            self.tracker_data_current = False
            self.update_status()

        self.after(0, apply_error)

    def load_tracker_station_default(self) -> None:
        path = get_tracker_station_file()
        if not path.exists():
            messagebox.showwarning(
                "Trackerstation",
                "Am konfigurierten Standardpfad wurde keine Stationsdatei gefunden:\n\n"
                f"{path}\n\n"
                "Bitte die Stationsdatei ablegen oder über „Station aus Datei wählen...“ auswählen.",
                parent=self,
            )
            self.log(f"Trackerstation nicht gefunden: {path}")
            self.set_current_action("Trackerstation nicht gefunden.")
            return
        self._load_tracker_station_from_path(path)

    def load_tracker_position_dialog(self) -> None:
        self.set_current_action("Trackerstation wird geladen...")
        file_path = filedialog.askopenfilename(
            title="Trackerstation aus Datei laden",
            initialdir=str(get_tracker_station_file().parent),
            initialfile=get_tracker_station_file().name,
            filetypes=[
                ("Textdateien", "*.txt *.csv"),
                ("Alle Dateien", "*.*"),
            ],
        )
        if not file_path:
            self.set_current_action("Bereit.")
            return

        self._load_tracker_station_from_path(Path(file_path))

    def _load_tracker_station_from_path(self, path: Path) -> None:
        self.set_current_action("Trackerstation wird geladen...")

        try:
            self._load_tracker_station_or_raise(path)
        except Exception as exc:
            self.log(f"Trackerstation konnte nicht geladen werden: {exc}")
            messagebox.showerror("Trackerstation", str(exc), parent=self)
            self.set_current_action("Trackerstation konnte nicht geladen werden.")
            return

        x, y, z = self.tracker_station_xyz
        messagebox.showinfo(
            "Trackerstation geladen",
            "Trackerstation geladen:\n\n"
            f"X = {x:.3f} mm\n"
            f"Y = {y:.3f} mm\n"
            f"Z = {z:.3f} mm",
            parent=self,
        )

    def _load_tracker_station_or_raise(self, path: Path) -> None:
        x, y, z = self._read_tracker_xyz_from_file(path)
        self.tracker_station_xyz = (x, y, z)
        self.update_map_visualization(keep_view=True)
        self.log(f"Trackerstation geladen: X={x:.3f}, Y={y:.3f}, Z={z:.3f} aus {path}")
        self.set_current_action("Trackerstation geladen.")
        self.update_status()

    def load_tracker_station_for_initialization(self, configured_path: str) -> bool:
        """Lädt den Trackerstandpunkt während der Initialisierung.

        Die Methode wird vom Initialisierungsdialog im GUI-Thread aufgerufen.
        Fehler werden an den Initialisierungsworkflow weitergereicht und dort
        im Status sowie im Log angezeigt.
        """
        path = project_path(configured_path)
        self.set_current_action("Trackerstation wird aus der Config geladen...")
        self._load_tracker_station_or_raise(path)
        return True

    @staticmethod
    def _read_tracker_xyz_from_file(path: Path) -> tuple[float, float, float]:
        if not path.exists():
            raise FileNotFoundError(f"Datei nicht gefunden: {path}")

        text = path.read_text(encoding="utf-8")

        for line_number, line in enumerate(text.splitlines(), start=1):
            raw = line.strip()
            if not raw or raw.startswith("#"):
                continue

            # Erwartetes Standardformat aus dem SA Measurement Plan:
            #   0.000000,0.000000,0.000000
            # Robustheit: auch Leerzeichen, Semikolon und Tabulatoren zulassen.
            parts = raw.replace(",", " ").replace(";", " ").replace("\t", " ").split()

            numeric_values: list[float] = []
            for part in parts:
                try:
                    numeric_values.append(float(part))
                except ValueError:
                    continue

            if len(numeric_values) >= 3:
                return numeric_values[0], numeric_values[1], numeric_values[2]

            raise ValueError(
                f"Zeile {line_number}: keine gültigen X/Y/Z-Koordinaten gefunden. "
                "Erwartet wird z. B. 0.000000,0.000000,0.000000"
            )

        raise ValueError(f"Datei enthält keine Trackerstation: {path}")

    def show_tracker_status(self) -> None:
        if self.tracker_state is None:
            self.log(
                "Tracker Status: "
                f"UDP={'gestartet' if self.tracker_ready else 'gestoppt'}, "
                f"Station={self._format_xyz(self.tracker_station_xyz)}, "
                f"Messung={self._format_xyz(self.current_lt_measurement_xyz)}"
            )
            return

        state = self.tracker_state
        age = getattr(state, "data_age_seconds", None)
        age_text = "-" if age is None else f"{float(age):.2f}s"

        self.log(
            "Tracker Status: "
            f"UDP={'gestartet' if self.tracker_ready else 'gestoppt'}, "
            f"receiving={getattr(state, 'receiving', False)}, "
            f"valid={getattr(state, 'data_valid', False)}, "
            f"stale={getattr(state, 'stale', True)}, "
            f"stable={getattr(state, 'stable', False)}, "
            f"age={age_text}, "
            f"count={getattr(state, 'measurement_count', 0)}, "
            f"Station={self._format_xyz(self.tracker_station_xyz)}, "
            f"Messung={self._format_xyz(self.current_lt_measurement_xyz)}"
        )

    # --------------------------------------------------
    # Drehmotor / Murata
    # --------------------------------------------------

    def _ensure_gyems_worker(self) -> bool:
        """Erzeugt den GYEMS-Worker bei Bedarf."""
        if self.gyems_worker is not None:
            return True

        if GyemsWorker is None:
            self.log("GyemsWorker konnte nicht importiert werden.")
            messagebox.showerror(
                "Drehmotor",
                "GyemsWorker konnte nicht importiert werden.",
                parent=self,
            )
            return False

        try:
            self.gyems_worker = GyemsWorker(
                on_event=self.on_gyems_event,
                on_state_changed=self.on_gyems_state_changed,
                poll_interval_s=0.2,
            )
            self.gyems_worker.start()
            self.log("GYEMS-Worker initialisiert.")
            return True
        except Exception as exc:
            self.gyems_worker = None
            self.log(f"GYEMS-Worker konnte nicht initialisiert werden: {exc}")
            messagebox.showerror("Drehmotor", str(exc), parent=self)
            return False

    def on_gyems_state_changed(self, state: Any) -> None:
        self.gyems_state = state

        def apply_state() -> None:
            self.drehmotor_ready = bool(getattr(state, "connected", False))
            self.gyems_connected = self.drehmotor_ready
            self.skr_connected = self.drehmotor_ready
            self.update_status()

        try:
            self.after(0, apply_state)
        except Exception:
            pass

    def on_gyems_event(self, event: Any) -> None:
        message = str(getattr(event, "message", event))
        level = str(getattr(getattr(event, "level", ""), "name", getattr(event, "level", "")))

        def apply_event() -> None:
            if level.upper() == "ERROR":
                self.log(f"GYEMS FEHLER: {message}")
                self.set_current_action(f"GYEMS Fehler: {message}")
                if bool(getattr(self, "_gyems_connect_dialog_pending", False)):
                    self._gyems_connect_dialog_pending = False
                    messagebox.showerror(
                        "Drehmotor verbinden",
                        "Die GYEMS-Verbindung konnte nicht geprüft werden:\n\n"
                        f"{message}",
                        parent=self,
                    )
            elif level.upper() == "WARNING":
                self.log(f"GYEMS WARNUNG: {message}")
            else:
                self.log(f"GYEMS: {message}")
                lower_message = message.lower()
                if "verbunden" in lower_message:
                    self._gyems_connect_dialog_pending = False
                    self.set_current_action("Drehmotor verbunden.")
                elif "getrennt" in lower_message:
                    self.set_current_action("Drehmotor getrennt.")
                elif "referenz gesetzt" in lower_message:
                    self.set_current_action("Drehmotor-Referenz gesetzt.")
                elif "gestoppt" in lower_message:
                    self.set_current_action("Drehmotor gestoppt.")

        try:
            self.after(0, apply_event)
        except Exception:
            pass

    def _send_gyems_command(self, command: str, **kwargs: Any) -> bool:
        if not self._ensure_gyems_worker():
            return False
        if self.gyems_worker is None or not hasattr(self.gyems_worker, "send_command"):
            self.log("GYEMS-Worker besitzt keine send_command(...)-Schnittstelle.")
            return False
        try:
            self.gyems_worker.send_command(command, **kwargs)
            return True
        except Exception as exc:
            self.log(f"GYEMS-Befehl '{command}' konnte nicht gesendet werden: {exc}")
            return False

    def set_drehmotor_reference_for_initialization(self) -> bool:
        if self.gyems_worker is None or self.gyems_state is None or not bool(getattr(self.gyems_state, "connected", False)):
            self.log("Initialisierung: ARN-Referenz nicht möglich, GYEMS ist nicht verbunden.")
            self.set_current_action("ARN-Referenz nicht möglich: GYEMS nicht verbunden.")
            return False

        self._update_reflector_aiming()
        aim = self.reflector_aim_result
        if aim is None or getattr(aim, "bearing_robot_deg", None) is None:
            self.log("Initialisierung: ARN-Referenz nicht möglich, keine gültige Reflektor-Sollrichtung vorhanden.")
            self.set_current_action("ARN-Referenz nicht möglich: keine Sollrichtung.")
            return False

        try:
            self.reflector_aim_reference_bearing_robot_deg = self._normalize_angle_360(
                float(getattr(aim, "bearing_robot_deg"))
            )
            self.reflector_aim_relative_target_deg = 0.0
            self.reflector_aim_relative_error_deg = None
            self.gyems_worker.send_command("set_reference_here")
            self.log(
                "Initialisierung: ARN-Referenz angefordert: "
                f"Richtung Referenz={self.reflector_aim_reference_bearing_robot_deg:.3f} deg."
            )
            self.set_current_action("ARN-Referenz gesetzt.")
            self.update_status()
            return True
        except Exception as exc:
            self.log(f"Initialisierung: ARN-Referenz fehlgeschlagen: {exc}")
            self.set_current_action("ARN-Referenz fehlgeschlagen.")
            return False

    def activate_arn_for_initialization(self) -> bool:
        if self.gyems_worker is None or self.gyems_state is None or not bool(getattr(self.gyems_state, "connected", False)):
            self.log("Initialisierung: ARN nicht aktiviert, GYEMS ist nicht verbunden.")
            self.set_current_action("ARN nicht möglich: GYEMS nicht verbunden.")
            return False
        if self.reflector_aim_reference_bearing_robot_deg is None:
            self.log("Initialisierung: ARN nicht aktiviert, Referenz fehlt.")
            self.set_current_action("ARN nicht möglich: Referenz fehlt.")
            return False

        self.arn_active = True
        self.arn_speed_cmd_dps = 0.0
        self._arn_last_log_state = None
        self._arn_last_sent_speed_dps = None
        self.log(
            "Initialisierung: ARN aktiviert "
            f"(kp={self.arn_control_kp:.2f}, Deadband={self.arn_control_deadband_deg:.2f} deg, "
            f"MaxSpeed={self.arn_control_max_speed_dps:.1f} deg/s)."
        )
        self.set_current_action("Reflektornachführung aktiv.")
        self.update_status()
        return True

    def connect_drehmotor(self) -> None:
        self.set_current_action("Drehmotor wird verbunden...")

        if CONFIG is None:
            self.log("GYEMS-Verbindung nicht möglich: Config ist nicht geladen.")
            messagebox.showerror("Drehmotor", "Config ist nicht geladen.", parent=self)
            self.set_current_action("Drehmotor-Verbindung fehlgeschlagen.")
            return

        if show_serial_connect_dialog is None:
            self.log("GYEMS-Verbindungsdialog ist nicht verfügbar.")
            messagebox.showerror(
                "Drehmotor",
                "GYEMS-Verbindungsdialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Drehmotor-Verbindung fehlgeschlagen.")
            return

        settings = show_serial_connect_dialog(
            self,
            title="Drehmotor verbinden",
            heading="GYEMS verbinden",
            device_name="GYEMS-Drehmotors",
            default_port=CONFIG.gyems.port,
            baudrate=CONFIG.gyems.baudrate,
            motor_id=CONFIG.gyems.motor_id,
        )
        if settings is None:
            self.set_current_action("Bereit.")
            return

        if settings.motor_id is None:
            self.log("GYEMS-Verbindung fehlgeschlagen: Motor-ID fehlt.")
            messagebox.showerror(
                "Drehmotor",
                "Im Verbindungsdialog wurde keine Motor-ID angegeben.",
                parent=self,
            )
            self.set_current_action("Drehmotor-Verbindung fehlgeschlagen.")
            return

        if not self._ensure_gyems_worker():
            self.set_current_action("Drehmotor konnte nicht initialisiert werden.")
            return

        try:
            self._gyems_connect_dialog_pending = True
            self.gyems_worker.send_command(
                "connect",
                port=settings.port,
                baudrate=settings.baudrate,
                motor_id=settings.motor_id,
            )
            self.log(
                f"GYEMS verbinden angefordert: {settings.port} @ "
                f"{settings.baudrate}, ID={settings.motor_id}."
            )
            self.set_current_action("Drehmotor-Verbindung wird aufgebaut...")
        except Exception as exc:
            self._gyems_connect_dialog_pending = False
            self.log(f"GYEMS verbinden fehlgeschlagen: {exc}")
            messagebox.showerror("Drehmotor", str(exc), parent=self)
            self.set_current_action("Drehmotor-Verbindung fehlgeschlagen.")

    def disconnect_drehmotor(self) -> None:
        self.set_current_action("Drehmotor wird getrennt...")
        self.arn_active = False
        self._send_arn_speed_command(0.0, force=True)

        if self.gyems_worker is None:
            self.drehmotor_ready = False
            self.gyems_connected = False
            self.skr_connected = False
            self.update_status()
            self.set_current_action("Drehmotor ist bereits getrennt.")
            return

        try:
            self.gyems_worker.send_command("disconnect")
            self.log("GYEMS trennen angefordert.")
            self.set_current_action("Drehmotor-Trennung angefordert.")
        except Exception as exc:
            self.log(f"GYEMS trennen fehlgeschlagen: {exc}")
            messagebox.showerror("Drehmotor", str(exc), parent=self)
            self.set_current_action("Drehmotor-Trennung fehlgeschlagen.")

    def drehmotor_set_reference(self) -> None:
        self.set_current_action("Drehmotor-Referenz wird gesetzt...")

        if not self._gyems_connected_for_command("Referenz setzen"):
            return

        # Fachliches Referenzmodell:
        # Beim Initialisieren wird der Reflektor mechanisch exakt auf den
        # Lasertracker ausgerichtet. Diese aktuelle geometrische Richtung wird
        # daher als Nullrichtung für die Nachführung gespeichert. Ab dann
        # wird nur noch die relative Richtungsänderung verfolgt.
        self._update_reflector_aiming()
        aim = self.reflector_aim_result
        if aim is None or getattr(aim, "bearing_robot_deg", None) is None:
            self.log("GYEMS Referenz setzen nicht möglich: keine gültige Reflektor-Sollrichtung vorhanden.")
            messagebox.showwarning(
                "Drehmotor Referenz",
                "Keine gültige Reflektor-Sollrichtung vorhanden.\n"
                "Bitte Tracker, Murata und Transformation prüfen.",
                parent=self,
            )
            self.set_current_action("Drehmotor-Referenz nicht möglich: keine Sollrichtung.")
            return

        try:
            self.reflector_aim_reference_bearing_robot_deg = self._normalize_angle_360(
                float(getattr(aim, "bearing_robot_deg"))
            )
            self.reflector_aim_relative_target_deg = 0.0
            self.reflector_aim_relative_error_deg = None

            self.gyems_worker.send_command("set_reference_here")
            self.log(
                "GYEMS Referenz setzen angefordert: "
                f"Richtung Referenz={self.reflector_aim_reference_bearing_robot_deg:.3f} deg."
            )
            self.set_current_action("Drehmotor-Referenz angefordert.")
            self.update_status()
        except Exception as exc:
            self.log(f"GYEMS Referenz setzen fehlgeschlagen: {exc}")
            messagebox.showerror("Drehmotor", str(exc), parent=self)
            self.set_current_action("Drehmotor-Referenz fehlgeschlagen.")

    def drehmotor_stop(self) -> None:
        self.set_current_action("Drehmotor wird gestoppt...")

        if self.gyems_worker is None:
            self.set_current_action("Drehmotor nicht initialisiert.")
            return

        try:
            self.gyems_worker.send_command("stop_motor")
            self.log("GYEMS Stop angefordert.")
            self.set_current_action("Drehmotor-Stop angefordert.")
        except Exception as exc:
            self.log(f"GYEMS Stop fehlgeschlagen: {exc}")
            messagebox.showerror("Drehmotor", str(exc), parent=self)
            self.set_current_action("Drehmotor-Stop fehlgeschlagen.")

    def show_drehmotor_status(self) -> None:
        state = self.gyems_state

        if state is None:
            message = "GYEMS Status: nicht initialisiert"
            self.log(message)
            messagebox.showinfo("Drehmotor Status", message, parent=self)
            return

        message = (
            "GYEMS Status:\n"
            f"  Verbunden: {'ja' if bool(getattr(state, 'connected', False)) else 'nein'}\n"
            f"  Status: {getattr(state, 'status_text', '-') or '-'}\n"
            f"  Port: {getattr(state, 'port', '-') or '-'}\n"
            f"  Baudrate: {getattr(state, 'baudrate', '-') or '-'}\n"
            f"  Motor-ID: {getattr(state, 'motor_id', '-') or '-'}\n"
            f"  Winkel absolut: {self._format_optional_float(getattr(state, 'angle_deg', None), precision=3, suffix=' deg')}\n"
            f"  Winkel relativ: {self._format_optional_float(getattr(state, 'relative_angle_deg', None), precision=3, suffix=' deg')}\n"
            f"  Referenzoffset: {self._format_optional_float(getattr(state, 'reference_offset_deg', None), precision=3, suffix=' deg')}\n"
            f"  Temperatur: {self._format_optional_float(getattr(state, 'temperature_C', None), precision=0, suffix=' °C')}\n"
            f"  Speed raw: {getattr(state, 'speed_raw', '-') if getattr(state, 'speed_raw', None) is not None else '-'}\n"
            f"  Encoder: {getattr(state, 'encoder_pos', '-') if getattr(state, 'encoder_pos', None) is not None else '-'}\n"
            f"  OK-Zähler: {int(getattr(state, 'ok_count', 0))}\n"
            f"  Fehler-Zähler: {int(getattr(state, 'error_count', 0))}\n"
            f"  Fehler: {getattr(state, 'error_text', None) or '-'}"
        )
        self.log(
            "GYEMS Status: "
            f"connected={bool(getattr(state, 'connected', False))}, "
            f"angle={self._format_optional_float(getattr(state, 'angle_deg', None), precision=3, suffix=' deg')}, "
            f"relative={self._format_optional_float(getattr(state, 'relative_angle_deg', None), precision=3, suffix=' deg')}, "
            f"error={getattr(state, 'error_text', None) or '-'}"
        )
        messagebox.showinfo("Drehmotor Status", message, parent=self)

    def show_gyems_diagnostic_dialog(self) -> None:
        self.set_current_action("GYEMS Diagnose wird geöffnet...")

        if show_gyems_diagnostic_dialog is None:
            self.log("GYEMS-Diagnosedialog ist nicht verfügbar.")
            messagebox.showerror(
                "GYEMS Diagnose",
                "GYEMS-Diagnosedialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: GYEMS-Diagnosedialog nicht verfügbar.")
            return

        if bool(getattr(self, "arn_active", False)):
            messagebox.showinfo(
                "GYEMS Diagnose",
                "Die Reflektornachführung ist aktiv.\n"
                "Für die manuelle GYEMS-Diagnose wird ARN deaktiviert und Speed=0 gesendet.",
                parent=self,
            )
            self.log("GYEMS Diagnose: ARN war aktiv und wird für die Diagnose deaktiviert.")
            self.deactivate_arn()

        try:
            show_gyems_diagnostic_dialog(
                parent=self,
                config=CONFIG,
                ensure_worker=self._ensure_gyems_worker,
                state_getter=lambda: self.gyems_state,
                send_command=lambda command, **kwargs: self.gyems_worker.send_command(command, **kwargs) if self.gyems_worker is not None else None,
                log=self.log,
                set_current_action=self.set_current_action,
            )
            self.set_current_action("GYEMS Diagnose geöffnet.")
        except Exception as exc:
            self.log(f"GYEMS-Diagnosedialog konnte nicht geöffnet werden: {exc}")
            messagebox.showerror("GYEMS Diagnose", str(exc), parent=self)
            self.set_current_action("GYEMS Diagnose konnte nicht geöffnet werden.")

    def _gyems_connected_for_command(self, action_name: str) -> bool:
        if self.gyems_worker is None or self.gyems_state is None or not bool(getattr(self.gyems_state, "connected", False)):
            self.log(f"GYEMS: {action_name} nicht möglich, Drehmotor ist nicht verbunden.")
            messagebox.showwarning(
                "Drehmotor",
                "GYEMS-Drehmotor ist nicht verbunden.",
                parent=self,
            )
            self.set_current_action(f"{action_name} nicht möglich: Drehmotor nicht verbunden.")
            return False
        return True

    def _ensure_gyro_worker(self) -> bool:
        """Erzeugt den Murata SCH16T-Worker bei Bedarf."""
        if self.gyro_worker is not None:
            return True

        if MurataWorker is None:
            self.log("MurataWorker konnte nicht importiert werden.")
            messagebox.showerror(
                "Murata",
                "MurataWorker konnte nicht importiert werden.",
                parent=self,
            )
            return False

        try:
            self.gyro_worker = MurataWorker(
                on_log=self.on_gyro_log,
                on_state_changed=self.on_gyro_state_changed,
            )
            self.gyro_worker.start()
            self.log("Murata SCH16T-Worker initialisiert.")
            return True
        except Exception as exc:
            self.gyro_worker = None
            self.log(f"Murata SCH16T-Worker konnte nicht initialisiert werden: {exc}")
            messagebox.showerror("Murata", str(exc), parent=self)
            return False

    def on_gyro_state_changed(self, state: Any) -> None:
        self.gyro_state = state

        def apply_state() -> None:
            self.gyro_ready = bool(getattr(state, "connected", False))
            self._check_trafo_validity_from_gyro()
            self.update_status()
            self.request_live_map_update()

        try:
            self.after(0, apply_state)
        except Exception:
            pass

    def on_gyro_log(self, text: str) -> None:
        def apply_log() -> None:
            self.log(f"Murata: {text}")
            lower_text = text.lower()
            if lower_text.startswith("fehler:") and bool(
                getattr(self, "_gyro_connect_dialog_pending", False)
            ):
                self._gyro_connect_dialog_pending = False
                messagebox.showerror(
                    "Murata verbinden",
                    "Die Murata-Verbindung konnte nicht geprüft werden:\n\n"
                    f"{text.removeprefix('FEHLER:').strip()}",
                    parent=self,
                )
                self.set_current_action("Murata SCH16T Verbindung fehlgeschlagen.")
            elif "murata sch16t verbunden" in lower_text:
                self._gyro_connect_dialog_pending = False
                self.set_current_action("Murata SCH16T verbunden.")
            elif "driftmessung abgeschlossen" in lower_text:
                self.set_current_action("Murata SCH16T Driftmessung abgeschlossen.")
            elif "drift gesetzt" in lower_text:
                self.set_current_action("Murata SCH16T Driftwert gesetzt.")
            elif "driftmessung gestoppt" in lower_text:
                self.set_current_action("Murata SCH16T Driftmessung gestoppt.")

        try:
            self.after(0, apply_log)
        except Exception:
            pass

    def connect_gyro(self) -> None:
        self.set_current_action("Murata SCH16T wird verbunden...")

        if CONFIG is None:
            messagebox.showerror("Murata", "CONFIG ist nicht geladen.", parent=self)
            self.set_current_action("Fehler: CONFIG nicht geladen.")
            return

        if show_serial_connect_dialog is None:
            self.log("Murata-Verbindungsdialog ist nicht verfügbar.")
            messagebox.showerror(
                "Murata",
                "Murata-Verbindungsdialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Murata SCH16T Verbindung fehlgeschlagen.")
            return

        settings = show_serial_connect_dialog(
            self,
            title="Murata verbinden",
            heading="Murata SCH16T verbinden",
            device_name="Murata SCH16T",
            default_port=CONFIG.murata.port,
            baudrate=CONFIG.murata.baudrate,
        )

        if settings is None:
            self.set_current_action("Bereit.")
            return

        if not self._ensure_gyro_worker():
            self.set_current_action("Murata SCH16T konnte nicht initialisiert werden.")
            return

        try:
            self._gyro_connect_dialog_pending = True
            self.gyro_worker.send_command(
                "connect",
                port=settings.port,
                baudrate=settings.baudrate,
            )
            self.log(
                f"Murata SCH16T verbinden angefordert: "
                f"{settings.port} @ {settings.baudrate}."
            )
            self.set_current_action("Murata SCH16T Verbindung wird aufgebaut...")
        except Exception as exc:
            self._gyro_connect_dialog_pending = False
            self.log(f"Murata SCH16T verbinden fehlgeschlagen: {exc}")
            messagebox.showerror("Murata", str(exc), parent=self)
            self.set_current_action("Murata SCH16T Verbindung fehlgeschlagen.")

    def disconnect_gyro(self) -> None:
        self.set_current_action("Murata SCH16T wird getrennt...")

        if self.gyro_worker is None:
            self.gyro_ready = False
            self.update_status()
            self.set_current_action("Murata SCH16T ist bereits getrennt.")
            return

        try:
            self.gyro_worker.send_command("disconnect")
            self.log("Murata SCH16T trennen angefordert.")
            self.set_current_action("Murata SCH16T Trennung angefordert.")
        except Exception as exc:
            self.log(f"Murata SCH16T trennen fehlgeschlagen: {exc}")
            messagebox.showerror("Murata", str(exc), parent=self)
            self.set_current_action("Murata SCH16T Trennung fehlgeschlagen.")

    def reset_gyro_angle(self) -> None:
        self.set_current_action("Murata SCH16T Winkel wird auf 0 gesetzt...")

        if not self._gyro_connected_for_command("Winkel auf 0 setzen"):
            return

        try:
            self.gyro_worker.send_command("reset_angle")
            self.gyro_reference_angle_deg = 0.0
            if self.trafo_valid:
                self._update_gyro_orientation_reference_from_trafo(log_result=False)
            self.log("Murata SCH16T Winkel auf 0 setzen angefordert.")
            self.set_current_action("Murata SCH16T Winkel auf 0 gesetzt.")
        except Exception as exc:
            self.log(f"Murata SCH16T Winkel-Reset fehlgeschlagen: {exc}")
            messagebox.showerror("Murata", str(exc), parent=self)
            self.set_current_action("Murata SCH16T Winkel-Reset fehlgeschlagen.")

    def determine_gyro_drift(self) -> None:
        self.set_current_action("Murata SCH16T Driftmessung wird vorbereitet...")

        if not self._gyro_connected_for_command("Drift bestimmen"):
            return

        if show_murata_drift_dialog is None:
            self.log("Murata Driftdialog ist nicht verfügbar.")
            messagebox.showerror(
                "Murata",
                "Murata Driftdialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: Murata Driftdialog nicht verfügbar.")
            return

        default_seconds = float(getattr(getattr(CONFIG, "murata", None), "default_drift_seconds", 10.0))

        try:
            show_murata_drift_dialog(
                parent=self,
                state_getter=lambda: self.gyro_state,
                send_gyro_command=self.gyro_worker.send_command,
                default_seconds=default_seconds,
                on_finished=self.on_gyro_drift_finished,
                log=lambda text: self.log(f"Murata: {text}"),
                set_current_action=self.set_current_action,
            )
        except Exception as exc:
            self.log(f"Murata Driftdialog konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Murata", str(exc), parent=self)
            self.set_current_action("Murata Driftdialog konnte nicht gestartet werden.")

    def on_gyro_drift_finished(self) -> None:
        self.set_current_action("Murata SCH16T Driftmessung abgeschlossen.")
        self.update_status()

    def show_gyro_status(self) -> None:
        state = self.gyro_state

        if state is None:
            message = "Murata SCH16T Status: nicht initialisiert"
            self.log(message)
            messagebox.showinfo("Murata Status", message, parent=self)
            return

        message = (
            "Murata SCH16T Status:\n"
            f"  Verbunden: {'ja' if bool(getattr(state, 'connected', False)) else 'nein'}\n"
            f"  Status: {getattr(state, 'status_text', '-')}\n"
            f"  Port: {getattr(state, 'port', '-') or '-'}\n"
            f"  Baudrate: {getattr(state, 'baudrate', '-') or '-'}\n"
            f"  Winkel: {float(getattr(state, 'angle_deg', 0.0)):+.6f} deg\n"
            f"  Rate: {float(getattr(state, 'rate_dps', 0.0)):+.6f} deg/s\n"
            f"  Drift: {float(getattr(state, 'drift_dps', 0.0)):+.10f} deg/s\n"
            f"  Gemessene Drift: {self._format_optional_float(getattr(state, 'pending_drift_dps', None), precision=10, suffix=' deg/s')}\n"
            f"  Drift-Fortschritt: {float(getattr(state, 'drift_progress', 0.0)) * 100.0:.1f}% "
            f"({float(getattr(state, 'drift_elapsed_s', 0.0)):.1f} / "
            f"{float(getattr(state, 'drift_duration_s', 0.0)):.1f} s)\n"
            f"  Gültige Datensätze: {int(getattr(state, 'valid_packets', 0))}\n"
            f"  Ungültige Zeilen: {int(getattr(state, 'invalid_lines', 0))}\n"
            f"  Driftmessung aktiv: {'ja' if bool(getattr(state, 'drift_active', False)) else 'nein'}"
        )
        self.log(
            "Murata SCH16T Status: "
            f"connected={bool(getattr(state, 'connected', False))}, "
            f"angle={float(getattr(state, 'angle_deg', 0.0)):+.6f} deg, "
            f"rate={float(getattr(state, 'rate_dps', 0.0)):+.6f} deg/s, "
            f"drift={float(getattr(state, 'drift_dps', 0.0)):+.10f} deg/s"
        )
        messagebox.showinfo("Murata Status", message, parent=self)

    def show_murata_test(self) -> None:
        """Öffnet das eigenständige SCH16T-Testfenster exklusiv am COM-Port."""
        if CONFIG is None:
            messagebox.showerror("Murata-Test", "CONFIG ist nicht geladen.", parent=self)
            return

        if show_murata_test_dialog is None:
            messagebox.showerror(
                "Murata-Test",
                "Das Murata-Testfenster ist nicht verfügbar.",
                parent=self,
            )
            return

        self.set_current_action("Murata-Testfenster geöffnet.")
        self.log("Murata-Testfenster geöffnet.")
        try:
            show_murata_test_dialog(
                self,
                default_port=CONFIG.murata.port,
                baudrate=CONFIG.murata.baudrate,
                state_getter=lambda: self.gyro_state,
                send_command=(
                    self.gyro_worker.send_command
                    if self.gyro_worker is not None
                    else None
                ),
            )
        except Exception as exc:
            self.log(f"Murata-Testfenster konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Murata-Test", str(exc), parent=self)
        finally:
            self.set_current_action("Bereit.")

    def _gyro_connected_for_command(self, action_name: str) -> bool:
        if self.gyro_worker is None or self.gyro_state is None or not bool(getattr(self.gyro_state, "connected", False)):
            self.log(f"Murata: {action_name} nicht möglich, Murata SCH16T ist nicht verbunden.")
            messagebox.showwarning(
                "Murata",
                "Murata SCH16T ist nicht verbunden.",
                parent=self,
            )
            self.set_current_action(f"{action_name} nicht möglich: Murata SCH16T nicht verbunden.")
            return False
        return True

    # --------------------------------------------------
    # System
    # --------------------------------------------------

    def initialize_system(self) -> None:
        self.set_current_action("Systeminitialisierung wird vorbereitet...")

        if CONFIG is None:
            messagebox.showerror("Initialisieren", "CONFIG ist nicht geladen.", parent=self)
            self.set_current_action("Fehler: CONFIG nicht geladen.")
            return

        if show_system_initialization_dialog is None:
            self.log("Initialisierungsdialog ist nicht verfügbar.")
            messagebox.showerror(
                "Initialisieren",
                "Initialisierungsdialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: Initialisierungsdialog nicht verfügbar.")
            return

        if show_trafo_dialog is None:
            self.log("Initialisierung nicht möglich: Trafo-Dialog ist nicht verfügbar.")
            messagebox.showerror(
                "Initialisieren",
                "Trafo-Dialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Initialisierung nicht möglich: Trafo-Dialog fehlt.")
            return

        if self.trafo_manager is None:
            self.log("Initialisierung nicht möglich: TrafoManager ist nicht verfügbar.")
            messagebox.showerror(
                "Initialisieren",
                "TrafoManager ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Initialisierung nicht möglich: TrafoManager fehlt.")
            return

        try:
            self.log("Initialisierungsdialog wird geöffnet.")
            self.set_current_action("Systeminitialisierung läuft...")

            show_system_initialization_dialog(
                parent=self,
                config=CONFIG,
                xyz_worker_getter=lambda: self.xyz_worker,
                ensure_xyz_worker=self._ensure_xyz_worker,
                xyz_state_getter=lambda: self.xyz_state,
                send_xyz_command=self._send_xyz_command,
                tracker_receiver_getter=lambda: self.tracker_receiver,
                tracker_data_current_getter=lambda: self.tracker_data_current,
                start_tracker=self.start_tracker,
                load_tracker_station=self.load_tracker_station_for_initialization,
                gyro_worker_getter=lambda: self.gyro_worker,
                ensure_gyro_worker=self._ensure_gyro_worker,
                gyro_state_getter=lambda: self.gyro_state,
                send_gyro_command=lambda command, **kwargs: self.gyro_worker.send_command(command, **kwargs) if self.gyro_worker is not None else None,
                gyems_worker_getter=lambda: self.gyems_worker,
                ensure_gyems_worker=self._ensure_gyems_worker,
                gyems_state_getter=lambda: self.gyems_state,
                send_gyems_command=lambda command, **kwargs: self.gyems_worker.send_command(command, **kwargs) if self.gyems_worker is not None else None,
                set_arn_reference=self.set_drehmotor_reference_for_initialization,
                activate_arn=self.activate_arn_for_initialization,
                arn_active_getter=lambda: self.arn_active,
                trafo_manager=self.trafo_manager,
                show_trafo_dialog=show_trafo_dialog,
                on_trafo_finished=self.on_trafo_finished,
                on_finished=self.on_system_initialization_finished,
                log=self.log,
            )

        except Exception as exc:
            self.log(f"Initialisierungsdialog konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Initialisieren", str(exc), parent=self)
            self.set_current_action("Systeminitialisierung konnte nicht gestartet werden.")
            self.update_status()

    def on_system_initialization_finished(self) -> None:
        self.set_current_action("Systeminitialisierung abgeschlossen.")
        self.update_status()

    def start_transformation(self) -> None:
        self.set_current_action("Transformation wird vorbereitet...")

        if self.transformation_z_prepare_pending:
            self.log("Transformation wird bereits vorbereitet.")
            self.set_current_action("Z-Homing vor Transformation läuft...")
            return

        if show_trafo_dialog is None:
            self.log("Trafo-Dialog ist nicht verfügbar.")
            messagebox.showerror(
                "Transformation",
                "Trafo-Dialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: Trafo-Dialog nicht verfügbar.")
            return

        if self.trafo_manager is None:
            self.log("Transformation nicht möglich: TrafoManager ist nicht verfügbar.")
            messagebox.showerror(
                "Transformation",
                "TrafoManager ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: TrafoManager nicht verfügbar.")
            return

        if not self.xyz_ready or self.xyz_worker is None:
            self.log("Transformation nicht möglich: XYZ ist nicht verbunden.")
            messagebox.showwarning(
                "Transformation",
                "XYZ ist nicht verbunden.",
                parent=self,
            )
            self.set_current_action("Transformation nicht möglich: XYZ nicht verbunden.")
            return

        if not self.homing_done:
            self.log("Transformation nicht möglich: XYZ-Homing wurde noch nicht durchgeführt.")
            messagebox.showwarning(
                "Transformation",
                "Bitte zuerst XYZ-Homing durchführen.",
                parent=self,
            )
            self.set_current_action("Transformation nicht möglich: Homing fehlt.")
            return

        if not self.tracker_ready or self.tracker_receiver is None:
            self.log("Transformation nicht möglich: Tracker UDP-Empfang läuft nicht.")
            messagebox.showwarning(
                "Transformation",
                "Tracker UDP-Empfang läuft nicht.",
                parent=self,
            )
            self.set_current_action("Transformation nicht möglich: Tracker nicht bereit.")
            return

        if not self.tracker_data_current:
            self.log("Transformation nicht möglich: keine aktuellen Trackerdaten vorhanden.")
            messagebox.showwarning(
                "Transformation",
                "Es sind keine aktuellen Trackerdaten vorhanden.",
                parent=self,
            )
            self.set_current_action("Transformation nicht möglich: keine aktuellen Trackerdaten.")
            return

        if bool(getattr(self.xyz_state, "busy", False)):
            self.log("Transformation nicht möglich: XYZ ist beschäftigt.")
            messagebox.showwarning(
                "Transformation",
                "XYZ ist noch beschäftigt.",
                parent=self,
            )
            self.set_current_action("Transformation nicht möglich: XYZ beschäftigt.")
            return

        home_z_enabled = bool(
            getattr(getattr(CONFIG, "xyz", None), "home_z_before_transformation", True)
        )
        if home_z_enabled:
            z_travel_mm = float(getattr(CONFIG.marker, "z_travel_mm", 176.0))
            self.transformation_z_prepare_pending = True
            self.transformation_z_prepare_started = False
            self.transformation_z_prepare_deadline = time.monotonic() + 180.0

            self.log(
                f"Z-Homing vor Transformation starten; danach Z_TRAVEL={z_travel_mm:.3f} mm."
            )
            self.set_current_action("Z-Homing vor Transformation läuft...")
            if not self._send_xyz_command(
                "prepare_transformation_z",
                z_travel_mm=z_travel_mm,
            ):
                self.transformation_z_prepare_pending = False
                return

            self.after(100, self._poll_transformation_z_preparation)
            return

        self.log("Z-Homing vor Transformation ist in der Config deaktiviert.")
        self._open_transformation_dialog()

    def _poll_transformation_z_preparation(self) -> None:
        if not self.transformation_z_prepare_pending:
            return

        state = self.xyz_state
        busy = bool(getattr(state, "busy", False)) if state is not None else False
        status = str(getattr(state, "status_text", "")) if state is not None else ""

        if busy or status in {"Homing Z", "Moving"}:
            self.transformation_z_prepare_started = True

        error_text = getattr(state, "error_text", None) if state is not None else None
        if error_text and status == "Error":
            self.transformation_z_prepare_pending = False
            self.log(f"Z-Homing vor Transformation fehlgeschlagen: {error_text}")
            self.set_current_action("Transformation abgebrochen: Z-Homing fehlgeschlagen.")
            messagebox.showerror(
                "Transformation",
                f"Z-Homing vor der Transformation fehlgeschlagen:\n\n{error_text}",
                parent=self,
            )
            return

        if self.transformation_z_prepare_started and not busy and status == "Connected":
            self.transformation_z_prepare_pending = False
            self.log("Z-Homing abgeschlossen; Z-Achse steht auf sicherer Fahrhöhe.")
            self._open_transformation_dialog()
            return

        if time.monotonic() >= self.transformation_z_prepare_deadline:
            self.transformation_z_prepare_pending = False
            self.log("Timeout beim Z-Homing vor der Transformation.")
            self.set_current_action("Transformation abgebrochen: Timeout beim Z-Homing.")
            messagebox.showerror(
                "Transformation",
                "Timeout beim Z-Homing vor der Transformation.",
                parent=self,
            )
            return

        self.after(100, self._poll_transformation_z_preparation)

    def _open_transformation_dialog(self) -> None:
        if not self.xyz_ready or self.xyz_worker is None:
            self.set_current_action("Transformation abgebrochen: XYZ nicht verbunden.")
            messagebox.showwarning("Transformation", "XYZ ist nicht verbunden.", parent=self)
            return
        if not self.tracker_data_current:
            self.set_current_action("Transformation abgebrochen: keine aktuellen Trackerdaten.")
            messagebox.showwarning(
                "Transformation",
                "Nach dem Z-Homing liegen keine aktuellen Trackerdaten vor.",
                parent=self,
            )
            return

        try:
            self.log("Transformationsdialog wird geöffnet.")
            self.set_current_action("Transformation läuft...")

            show_trafo_dialog(
                parent=self,
                xyz_worker=self.xyz_worker,
                tracker_receiver=self.tracker_receiver,
                xyz_state_getter=lambda: self.xyz_state,
                trafo_manager=self.trafo_manager,
                on_finished=self.on_trafo_finished,
                log=self.log,
            )

        except Exception as exc:
            self.log(f"Trafo-Dialog konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Transformation", str(exc), parent=self)
            self.set_current_action("Transformation konnte nicht gestartet werden.")
            self.update_status()

    def on_trafo_finished(self) -> None:
        if self.trafo_manager is not None:
            self.trafo_valid = bool(getattr(self.trafo_manager, "valid", False))

        if self.trafo_valid:
            self._update_gyro_orientation_reference_from_trafo(log_result=True)

        self.update_map_visualization(keep_view=False)
        self.set_current_action("Transformation abgeschlossen.")
        self.update_status()

    def offset_calibration(self) -> None:
        self.set_current_action("Marker-/Reflektorkalibrierung wird vorbereitet...")

        if show_marker_offset_calibration_dialog is None:
            self.log("Marker-/Reflektorkalibrierung ist nicht verfügbar.")
            messagebox.showerror(
                "Marker-/Reflektorkalibrierung",
                "Der Kalibrierungsdialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: Kalibrierungsdialog nicht verfügbar.")
            return

        if not self.xyz_ready or self.xyz_worker is None:
            self.log("Marker-/Reflektorkalibrierung nicht möglich: XYZ ist nicht verbunden.")
            messagebox.showwarning(
                "Marker-/Reflektorkalibrierung",
                "XYZ ist nicht verbunden.",
                parent=self,
            )
            self.set_current_action("Kalibrierung nicht möglich: XYZ nicht verbunden.")
            return

        if not self.homing_done:
            self.log("Marker-/Reflektorkalibrierung nicht möglich: XYZ-Homing wurde noch nicht durchgeführt.")
            messagebox.showwarning(
                "Marker-/Reflektorkalibrierung",
                "Bitte zuerst XYZ-Homing durchführen.",
                parent=self,
            )
            self.set_current_action("Kalibrierung nicht möglich: Homing fehlt.")
            return

        if not self.tracker_ready or self.tracker_receiver is None:
            self.log("Marker-/Reflektorkalibrierung nicht möglich: Tracker UDP-Empfang läuft nicht.")
            messagebox.showwarning(
                "Marker-/Reflektorkalibrierung",
                "Tracker UDP-Empfang läuft nicht.",
                parent=self,
            )
            self.set_current_action("Kalibrierung nicht möglich: Tracker nicht bereit.")
            return

        if not self.tracker_data_current:
            self.log("Marker-/Reflektorkalibrierung nicht möglich: keine aktuellen Trackerdaten vorhanden.")
            messagebox.showwarning(
                "Marker-/Reflektorkalibrierung",
                "Es sind keine aktuellen Trackerdaten vorhanden.",
                parent=self,
            )
            self.set_current_action("Kalibrierung nicht möglich: keine aktuellen Trackerdaten.")
            return

        try:
            self.log("Marker-/Reflektorkalibrierung wird geöffnet.")
            self.set_current_action("Marker-/Reflektorkalibrierung läuft...")

            show_marker_offset_calibration_dialog(
                parent=self,
                xyz_worker=self.xyz_worker,
                tracker_receiver=self.tracker_receiver,
                xyz_state_getter=lambda: self.xyz_state,
                on_finished=self.on_marker_offset_calibration_finished,
                log=self.log,
            )

        except Exception as exc:
            self.log(f"Kalibrierungsdialog konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Marker-/Reflektorkalibrierung", str(exc), parent=self)
            self.set_current_action("Marker-/Reflektorkalibrierung konnte nicht gestartet werden.")
            self.update_status()

    def on_marker_offset_calibration_finished(self) -> None:
        self.set_current_action("Marker-/Reflektorkalibrierung abgeschlossen.")
        self.update_status()

    def calibrate_marker_height(self) -> None:
        self.set_current_action("Markerhöhen-Kalibrierung wird vorbereitet...")

        if CONFIG is None:
            messagebox.showerror("Markerhöhe", "CONFIG ist nicht geladen.", parent=self)
            self.set_current_action("Fehler: CONFIG nicht geladen.")
            return

        if show_marker_height_calibration_dialog is None:
            self.log("Markerhöhen-Dialog ist nicht verfügbar.")
            messagebox.showerror(
                "Markerhöhe",
                "Markerhöhen-Dialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: Markerhöhen-Dialog nicht verfügbar.")
            return

        if not self.xyz_ready or self.xyz_worker is None:
            self.log("Markerhöhen-Kalibrierung nicht möglich: XYZ ist nicht verbunden.")
            messagebox.showwarning(
                "Markerhöhe",
                "XYZ ist nicht verbunden.",
                parent=self,
            )
            self.set_current_action("Markerhöhen-Kalibrierung nicht möglich: XYZ nicht verbunden.")
            return

        if not self.homing_done:
            self.log("Markerhöhen-Kalibrierung nicht möglich: XYZ-Homing wurde noch nicht durchgeführt.")
            messagebox.showwarning(
                "Markerhöhe",
                "Bitte zuerst XYZ-Homing durchführen.",
                parent=self,
            )
            self.set_current_action("Markerhöhen-Kalibrierung nicht möglich: Homing fehlt.")
            return

        try:
            self.log("Markerhöhen-Dialog wird geöffnet.")
            self.set_current_action("Markerhöhen-Kalibrierung läuft...")

            show_marker_height_calibration_dialog(
                parent=self,
                config=CONFIG,
                xyz_state_getter=lambda: self.xyz_state,
                send_xyz_command=self._send_xyz_command,
                read_xyz_position=self.read_xyz_position,
                log=self.log,
                set_current_action=self.set_current_action,
                on_finished=self.on_marker_height_calibration_finished,
            )

        except Exception as exc:
            self.log(f"Markerhöhen-Dialog konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Markerhöhe", str(exc), parent=self)
            self.set_current_action("Markerhöhen-Kalibrierung konnte nicht gestartet werden.")
            self.update_status()

    def on_marker_height_calibration_finished(self) -> None:
        self.set_current_action("Markerhöhen-Kalibrierung abgeschlossen.")
        self.update_status()


    def mark_points_dialog(self) -> None:
        self.set_current_action("Punkte markieren wird vorbereitet...")

        if show_point_marking_dialog is None:
            self.log("Punkte-markieren-Dialog ist nicht verfügbar.")
            messagebox.showerror(
                "Punkte markieren",
                "Punkte-markieren-Dialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: Punkte-markieren-Dialog nicht verfügbar.")
            return

        if not self.xyz_ready or self.xyz_worker is None:
            self.log("Punkte markieren nicht möglich: XYZ ist nicht verbunden.")
            messagebox.showwarning(
                "Punkte markieren",
                "XYZ ist nicht verbunden.",
                parent=self,
            )
            self.set_current_action("Punkte markieren nicht möglich: XYZ nicht verbunden.")
            return

        if not self.homing_done:
            self.log("Punkte markieren nicht möglich: XYZ-Homing wurde noch nicht durchgeführt.")
            messagebox.showwarning(
                "Punkte markieren",
                "Bitte zuerst XYZ-Homing durchführen.",
                parent=self,
            )
            self.set_current_action("Punkte markieren nicht möglich: Homing fehlt.")
            return

        if not self.points:
            self.log("Punkte markieren nicht möglich: keine Punkte geladen.")
            messagebox.showwarning(
                "Punkte markieren",
                "Es sind keine Punkte geladen.",
                parent=self,
            )
            self.set_current_action("Punkte markieren nicht möglich: keine Punkte geladen.")
            return

        if self.trafo_manager is None:
            self.log("Punkte markieren nicht möglich: TrafoManager ist nicht verfügbar.")
            messagebox.showerror(
                "Punkte markieren",
                "Die Transformationsfunktion ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Punkte markieren nicht möglich: Transformation nicht verfügbar.")
            return

        if not bool(getattr(self.trafo_manager, "valid", False)):
            self.log("Punkte markieren nicht möglich: keine gültige Transformation vorhanden.")
            if self._ask_start_transformation_for_marking():
                self.log("Transformation wurde aus dem Markierdialog angefordert.")
                self.set_current_action("Transformation wird vor dem Markieren gestartet...")
                self.after(50, self.start_transformation)
            else:
                self.set_current_action("Punkte markieren abgebrochen: keine gültige Transformation.")
            return

        try:
            self.log("Punkte-markieren-Dialog wird geöffnet.")
            self.set_current_action("Punkte markieren...")

            show_point_marking_dialog(
                parent=self,
                points=self.points,
                xyz_worker=self.xyz_worker,
                xyz_state_getter=lambda: self.xyz_state,
                trafo_manager=self.trafo_manager,
                tracker_receiver=self.tracker_receiver,
                on_points_changed=self._on_marking_points_changed,
                on_finished=self.on_point_marking_finished,
                on_checkpoint=self._autosave_checkpoint,
                log=self.log,
            )

        except Exception as exc:
            self.log(f"Punkte-markieren-Dialog konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Punkte markieren", str(exc), parent=self)
            self.set_current_action("Punkte markieren konnte nicht gestartet werden.")
            self.update_status()

    def _ask_start_transformation_for_marking(self) -> bool:
        """Fragt mit eindeutig beschrifteten Schaltflächen nach einer Transformation."""

        result = {"start": False}
        dialog = tk.Toplevel(self)
        dialog.title("Keine gültige Transformation")
        dialog.transient(self)
        dialog.resizable(False, False)
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=18)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=(
                "Für die Absteckung ist eine gültige Transformation erforderlich.\n\n"
                "Soll die Transformation jetzt durchgeführt werden?"
            ),
            justify="left",
            wraplength=460,
        ).grid(row=0, column=0, columnspan=2, padx=4, pady=(0, 18), sticky="w")

        def finish(start: bool) -> None:
            result["start"] = start
            dialog.destroy()

        ttk.Button(
            frame,
            text="Transformation durchführen",
            command=lambda: finish(True),
            width=28,
        ).grid(row=1, column=0, padx=(0, 6), sticky="ew")
        ttk.Button(
            frame,
            text="Abbrechen",
            command=lambda: finish(False),
            width=16,
        ).grid(row=1, column=1, padx=(6, 0), sticky="ew")

        dialog.protocol("WM_DELETE_WINDOW", lambda: finish(False))
        dialog.update_idletasks()
        x = self.winfo_rootx() + max((self.winfo_width() - dialog.winfo_width()) // 2, 0)
        y = self.winfo_rooty() + max((self.winfo_height() - dialog.winfo_height()) // 2, 0)
        dialog.geometry(f"+{x}+{y}")
        self.wait_window(dialog)
        return bool(result["start"])

    def on_point_marking_finished(self) -> None:
        self.set_current_action("Punkte markieren abgeschlossen.")
        self.refresh_points(keep_map_view=True)
        self._autosave_checkpoint("Markierauftrag beendet")
        self.update_status()

    def _on_marking_points_changed(self) -> None:
        self.refresh_points(keep_map_view=True)
        self._autosave_checkpoint("Markierergebnis aktualisiert")

    def test_marking_dialog(self) -> None:
        self.set_current_action("Testmarkierung wird vorbereitet...")

        if show_test_marking_dialog is None:
            self.log("Testmarkierungsdialog ist nicht verfügbar.")
            messagebox.showerror(
                "Testmarkierung",
                "Testmarkierungsdialog ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Fehler: Testmarkierungsdialog nicht verfügbar.")
            return

        if not self.xyz_ready or self.xyz_worker is None:
            self.log("Testmarkierung nicht möglich: XYZ ist nicht verbunden.")
            messagebox.showwarning(
                "Testmarkierung",
                "XYZ ist nicht verbunden.",
                parent=self,
            )
            self.set_current_action("Testmarkierung nicht möglich: XYZ nicht verbunden.")
            return

        if not self.homing_done:
            self.log("Testmarkierung nicht möglich: XYZ-Homing wurde noch nicht durchgeführt.")
            messagebox.showwarning(
                "Testmarkierung",
                "Bitte zuerst XYZ-Homing durchführen.",
                parent=self,
            )
            self.set_current_action("Testmarkierung nicht möglich: Homing fehlt.")
            return

        try:
            self.log("Testmarkierungsdialog wird geöffnet.")
            self.set_current_action("Testmarkierung bereit.")
            show_test_marking_dialog(
                parent=self,
                xyz_worker=self.xyz_worker,
                xyz_state_getter=lambda: self.xyz_state,
                on_finished=self.on_test_marking_finished,
                log=self.log,
            )
        except Exception as exc:
            self.log(f"Testmarkierungsdialog konnte nicht gestartet werden: {exc}")
            messagebox.showerror("Testmarkierung", str(exc), parent=self)
            self.set_current_action("Testmarkierung konnte nicht gestartet werden.")
            self.update_status()

    def on_test_marking_finished(self) -> None:
        self.set_current_action("Testmarkierung abgeschlossen.")
        self.update_status()

    def investigation_marking_dialog(self) -> None:
        """Öffnet die temporäre Serienmarkierung für Untersuchungen ohne Kontrollmessung."""
        if show_investigation_marking_dialog is None:
            messagebox.showerror(
                "Untersuchungen",
                "Der Untersuchungsdialog ist nicht verfügbar.",
                parent=self,
            )
            return
        if not self.xyz_ready or self.xyz_worker is None:
            messagebox.showwarning("Untersuchungen", "XYZ ist nicht verbunden.", parent=self)
            return
        if not self.homing_done:
            messagebox.showwarning(
                "Untersuchungen",
                "Bitte zuerst XYZ-Homing durchführen.",
                parent=self,
            )
            return
        self.log("Untersuchungsdialog für zufällige Markierungen wird geöffnet.")
        show_investigation_marking_dialog(
            parent=self,
            xyz_worker=self.xyz_worker,
            xyz_state_getter=lambda: self.xyz_state,
            log=self.log,
        )

    def activate_arn(self) -> None:
        self.set_current_action("Reflektornachführung wird aktiviert...")

        if not self._gyems_connected_for_command("Reflektornachführung aktivieren"):
            return

        if self.reflector_aim_reference_bearing_robot_deg is None:
            self.log("Reflektornachführung nicht aktiviert: Drehmotor-Referenz fehlt.")
            messagebox.showwarning(
                "Reflektornachführung",
                "Bitte zuerst den Reflektor mechanisch auf den Tracker ausrichten\n"
                "und dann Drehmotor -> Referenz setzen.",
                parent=self,
            )
            self.set_current_action("Reflektornachführung nicht möglich: Referenz fehlt.")
            return

        self.arn_active = True
        self.arn_speed_cmd_dps = 0.0
        self._arn_last_log_state = None
        self._arn_last_sent_speed_dps = None
        self.log(
            "Reflektornachführung aktiviert "
            f"(kp={self.arn_control_kp:.2f}, Deadband={self.arn_control_deadband_deg:.2f} deg, "
            f"MaxSpeed={self.arn_control_max_speed_dps:.1f} deg/s)."
        )
        self.set_current_action("Reflektornachführung aktiv.")
        self.update_status()

    def deactivate_arn(self) -> None:
        self.set_current_action("Reflektornachführung wird deaktiviert...")
        self.arn_active = False
        self._send_arn_speed_command(0.0, force=True)
        self.arn_speed_cmd_dps = 0.0
        self._arn_last_log_state = None
        self.log("Reflektornachführung deaktiviert. GYEMS-Speed auf 0 gesetzt.")
        self.set_current_action("Reflektornachführung inaktiv.")
        self.update_status()

    def show_active_config(self) -> None:
        message = "Config konnte nicht geladen werden." if CONFIG is None else self._format_config_text()
        self.log("Aktive Config angezeigt.")
        messagebox.showinfo("Aktive Config", message, parent=self)

    def reload_config(self) -> None:
        self.set_current_action("Config wird neu geladen...")

        if reload_active_config is None:
            self.log("Config neu laden nicht möglich: Ladefunktion ist nicht verfügbar.")
            messagebox.showerror(
                "Config neu laden",
                "Die Config-Ladefunktion ist nicht verfügbar.",
                parent=self,
            )
            self.set_current_action("Config konnte nicht neu geladen werden.")
            return

        try:
            reload_active_config()
        except Exception as exc:
            self.log(f"FEHLER beim Neuladen der Config: {exc}")
            messagebox.showerror(
                "Config neu laden",
                "Die Config konnte nicht neu geladen werden.\n\n"
                f"Die bisherige Config bleibt aktiv.\n\n{exc}",
                parent=self,
            )
            self.set_current_action("Config konnte nicht neu geladen werden.")
            return

        arn_was_active = bool(self.arn_active)
        if arn_was_active:
            self.deactivate_arn()

        self.trafo_gyro_invalid_threshold_deg = float(
            getattr(CONFIG.transformation, "gyro_invalid_threshold_deg", 0.03)
        )
        self.arn_control_kp = float(getattr(CONFIG.arn, "kp", 2.0))
        self.arn_control_deadband_deg = float(getattr(CONFIG.arn, "deadband_deg", 0.5))
        self.arn_control_max_speed_dps = float(getattr(CONFIG.arn, "max_speed_deg_s", 20.0))
        self.arn_command_interval_s = max(
            0.01,
            float(getattr(CONFIG.arn, "command_interval_ms", 150)) / 1000.0,
        )
        self.reflector_aim_direction_sign = float(
            getattr(CONFIG.arn, "direction_sign", 1.0)
        )

        trafo_was_valid = bool(
            self.trafo_manager is not None
            and getattr(self.trafo_manager, "valid", False)
        )
        if trafo_was_valid:
            self._invalidate_project_transformation(
                "Config neu geladen; Transformation muss neu bestimmt werden."
            )

        self.update_map_visualization(keep_view=True)
        self.update_status()
        self.log(f"Config erfolgreich neu geladen: {CONFIG_PATH}")

        notes = ["Die Config wurde erfolgreich neu geladen."]
        if trafo_was_valid:
            notes.append("Die bisherige Transformation wurde aus Sicherheitsgründen ungültig gesetzt.")
        if arn_was_active:
            notes.append("Die Reflektornachführung wurde deaktiviert.")
        notes.append(
            "Geänderte COM-Ports, Baudraten oder der UDP-Port werden erst nach "
            "Trennen und erneutem Verbinden der jeweiligen Komponente verwendet."
        )
        messagebox.showinfo("Config neu laden", "\n\n".join(notes), parent=self)
        self.set_current_action("Config erfolgreich neu geladen.")

    # --------------------------------------------------
    # Point handling
    # --------------------------------------------------

    def load_demo_points(self) -> None:
        self.points = create_demo_points()
        self.selected_point_name = self.points[0].name if self.points else None
        self._apply_demo_scene()
        self.refresh_points(keep_map_view=False)
        self.log("Demo-Punkte geladen.")

    def refresh_points(self, *, keep_map_view: bool = True) -> None:
        for point in self.points:
            point.selected = point.name == self.selected_point_name

        self._update_point_list()
        self.update_map_visualization(keep_view=True)
        self.map_view.set_points(self.points, keep_view=keep_map_view)
        self._update_selected_label()
        self._update_point_count_label()

    def _update_point_list(self) -> None:
        if not hasattr(self, "point_tree"):
            return

        current_selection = self.selected_point_name
        for item in self.point_tree.get_children():
            self.point_tree.delete(item)

        for point in self.points:
            remark = str(getattr(point, "remark", "")).strip()
            self.point_tree.insert(
                "",
                "end",
                iid=point.name,
                values=(
                    point.name,
                    self._point_status_display(point),
                    self._marker_shape_symbol(point),
                    remark,
                ),
            )

        if current_selection and any(point.name == current_selection for point in self.points):
            try:
                self.point_tree.selection_set(current_selection)
                self.point_tree.focus(current_selection)
                self.point_tree.see(current_selection)
            except Exception:
                pass

    def on_point_tree_selected(self, _event: tk.Event | None = None) -> None:
        if not hasattr(self, "point_tree"):
            return

        selection = self.point_tree.selection()
        if not selection:
            return

        name = str(selection[0])
        if name == self.selected_point_name:
            return

        if not any(point.name == name for point in self.points):
            return

        self.selected_point_name = name
        for point in self.points:
            point.selected = point.name == self.selected_point_name
        self.map_view.set_points(self.points, keep_view=True)
        self._update_selected_label()
        self.set_current_action(f"Punkt {name} ausgewählt.")

    def on_point_tree_double_click(self, _event: tk.Event | None = None) -> None:
        point = self.selected_point()
        if point is not None:
            self.set_current_action(f"Punkt {point.name} ausgewählt.")

    def select_point_by_name(self, name: str) -> None:
        if not any(point.name == name for point in self.points):
            return
        self.selected_point_name = name
        self.refresh_points(keep_map_view=True)
        self.set_current_action(f"Punkt {name} ausgewählt.")

    def selected_point(self) -> StakeoutPoint | None:
        for point in self.points:
            if point.name == self.selected_point_name:
                return point
        return None

    def _update_selected_label(self) -> None:
        point = self.selected_point()
        if point is None:
            if self.lbl_selected_point is not None:
                self.lbl_selected_point.configure(text="Auswahl: -")
            self._set_point_detail_values(
                name="-",
                coordinates="-",
                status="-",
                marker="-",
                remark="-",
            )
            return

        if self.lbl_selected_point is not None:
            self.lbl_selected_point.configure(text=f"Auswahl: {point.name} | {point.status_text}")

        remark = str(getattr(point, "remark", "")).strip() or "-"
        marker_code = getattr(point, "marker_code", 1)
        marker_shape = str(getattr(point, "marker_shape", "plus")).strip()
        marker_text = self._marker_shape_label(marker_shape)

        self._set_point_detail_values(
            name=str(point.name),
            coordinates=point.xyz_text(),
            status=self._point_status_display(point),
            marker=f"{marker_code} - {marker_text}",
            remark=remark,
        )

    def _set_point_detail_values(
            self,
            *,
            name: str,
            coordinates: str,
            status: str,
            marker: str,
            remark: str,
    ) -> None:
        values = {
            "name": name,
            "coordinates": coordinates,
            "status": status,
            "marker": marker,
            "remark": remark,
        }

        labels = getattr(self, "point_detail_value_labels", {})
        for key, value in values.items():
            label = labels.get(key)
            if label is not None:
                label.configure(text=value)

    @staticmethod
    def _marker_shape_label(marker_shape: str) -> str:
        labels = {
            "plus": "Plus",
            "cross": "Kreuz",
            "circle_point": "Kreis/Punkt",
            "plus_circle": "Plus/Kreis",
            "plus_double_circle": "Plus/Doppelkreis",
            "plus_open_point": "Plus/freie Mitte/Punkt",
            "cross_open_point": "X/freie Mitte/Punkt",
            "square_point": "Quadrat/Punkt",
            "none": "Keine",
        }
        return labels.get(str(marker_shape).strip(), str(marker_shape).strip() or "-")

    def _marker_shape_symbol(self, point: StakeoutPoint) -> str:
        marker_shape = str(getattr(point, "marker_shape", "plus")).strip()
        symbols = {
            "plus": "+",
            "cross": "X",
            "circle_point": "○",
            "plus_circle": "+○",
            "plus_double_circle": "+◎",
            "plus_open_point": "+·",
            "cross_open_point": "X·",
            "square_point": "□·",
            "none": "-",
        }
        return symbols.get(marker_shape, self._marker_shape_label(marker_shape))

    @staticmethod
    def _point_status_display(point: StakeoutPoint) -> str:
        if str(getattr(point, "marking_state", "")) in {"in_progress", "uncertain"}:
            return "Status unklar"
        if str(getattr(point, "marking_state", "")) == "marked_measurement_failed":
            return "markiert / Messung fehlgeschlagen"
        if bool(getattr(point, "marked", False)):
            return "abgesteckt"
        if bool(getattr(point, "reachable", False)):
            if getattr(point, "reachability_quality", "") == "estimated":
                return "voraussichtlich erreichbar"
            return "erreichbar"
        return "nicht erreichbar"

    # --------------------------------------------------
    # Demo scene / reachability placeholder
    # --------------------------------------------------

    def _apply_demo_scene(self) -> None:
        """Aktualisiert die Kartenvisualisierung ohne Demo-Arbeitsbereich.

        Der Name bleibt aus Kompatibilitätsgründen erhalten, wird aber nicht mehr
        für einen künstlichen Rahmen um die Punkte verwendet. Der Arbeitsbereich
        wird nur aus der aktiven Transformation berechnet.
        """

        self.update_map_visualization(keep_view=True)

    def request_live_map_update(self) -> None:
        """Fordert ein gedrosseltes Kartenupdate an.

        Tracker und Murata können deutlich schneller Daten liefern als die GUI
        sinnvoll zeichnen sollte. Die Karte wird daher auf die konfigurierte
        Anzeige-Rate begrenzt.
        """

        if not hasattr(self, "map_view"):
            return

        now = time.monotonic()
        interval_s = max(float(getattr(self, "map_update_interval_ms", 200)) / 1000.0, 0.05)
        elapsed_s = now - float(getattr(self, "_last_map_update_time_s", 0.0))

        if elapsed_s >= interval_s:
            self._last_map_update_time_s = now
            self._pending_map_update_after_id = None
            self.update_map_visualization(keep_view=True)
            return

        if getattr(self, "_pending_map_update_after_id", None) is not None:
            return

        delay_ms = max(int((interval_s - elapsed_s) * 1000.0), 1)

        def run_delayed_update() -> None:
            self._pending_map_update_after_id = None
            self._last_map_update_time_s = time.monotonic()
            self.update_map_visualization(keep_view=True)

        try:
            self._pending_map_update_after_id = self.after(delay_ms, run_delayed_update)
        except Exception:
            self._pending_map_update_after_id = None

    def update_map_visualization(self, *, keep_view: bool = True) -> None:
        """Berechnet und zeichnet Arbeitsbereich, Frontpfeil, Reflektor und Marker."""

        if not hasattr(self, "map_view"):
            return

        if self.tracker_station_xyz is not None:
            self.map_view.set_tracker_position((self.tracker_station_xyz[0], self.tracker_station_xyz[1]))
        else:
            self.map_view.set_tracker_position(None)

        if build_map_visualization_state is None or CONFIG is None:
            if hasattr(self.map_view, "set_robot_visualization"):
                self.map_view.set_robot_visualization(
                    workspace_polygon=None,
                    wagon_outline_polygon=None,
                    front_arrow=None,
                    reflector_position=None,
                    marker_position=None,
                )
            else:
                self.map_view.set_robot_workspace_polygon(None)
            return

        live_reflector_lt_xyz = (
            self.current_lt_measurement_xyz
            if self.tracker_data_current
            else self.last_live_reflector_lt_xyz
        )

        state = build_map_visualization_state(
            trafo_manager=self.trafo_manager,
            config=CONFIG,
            xyz_state=self.xyz_state,
            live_reflector_lt_xyz=live_reflector_lt_xyz,
            live_orientation_lt_deg=self._current_gyro_orientation_lt_deg(),
        )

        # Dreistufige Erreichbarkeit:
        # - ohne Trafo konservative Live-Schätzung aus Wagenpose und Arbeitsraum,
        # - mit Trafo genaue Symbolprüfung in Roboterkoordinaten,
        # - unmittelbar vor der Markierung zusätzliche Textprüfung im Dialog.
        self._update_live_reachability_from_visualization(
            state.workspace_polygon,
            precise=self._map_visualization_valid_for_reachability(),
        )

        display_state = state
        if self._map_visualization_has_robot_geometry(state):
            self._last_robot_map_visualization_state = state
        elif self._last_robot_map_visualization_state is not None:
            display_state = self._last_robot_map_visualization_state

        if hasattr(self.map_view, "set_robot_visualization"):
            self.map_view.set_robot_visualization(
                workspace_polygon=display_state.workspace_polygon,
                wagon_outline_polygon=display_state.wagon_outline_polygon,
                front_arrow=display_state.front_arrow,
                reflector_position=display_state.reflector_position,
                marker_position=display_state.marker_position,
            )
        else:
            self.map_view.set_robot_workspace_polygon(display_state.workspace_polygon)

        if not keep_view:
            self.map_view.zoom_all()

    @staticmethod
    def _map_visualization_has_robot_geometry(state: Any) -> bool:
        if state is None:
            return False
        return any(
            getattr(state, name, None) is not None
            for name in (
                "workspace_polygon",
                "wagon_outline_polygon",
                "front_arrow",
                "reflector_position",
                "marker_position",
            )
        )

    def _map_visualization_valid_for_reachability(self) -> bool:
        return bool(
            getattr(self, "trafo_valid", False)
            and self.trafo_manager is not None
            and getattr(self.trafo_manager, "valid", False)
        )

    def _update_live_reachability_from_visualization(
            self,
            workspace_polygon: list[tuple[float, float]] | None,
            *,
            precise: bool,
    ) -> None:
        """Aktualisiert die Anzeige-Erreichbarkeit aus dem live dargestellten Markierbereich.

        Diese Erreichbarkeit ist bewusst eine Bedien-/Visualisierungshilfe. Sie
        ändert nicht die Transformations- oder Markierlogik, sondern sorgt nur
        dafür, dass Punktfarben, Punktliste und Zähler zur aktuell angezeigten
        Kartenpose passen.
        """

        if not self.points:
            return

        if precise and evaluate_points_reachability is not None and apply_reachability_to_points is not None:
            before = [
                (bool(getattr(point, "reachable", False)), getattr(point, "reachability_quality", ""))
                for point in self.points
            ]
            results = evaluate_points_reachability(
                points=self.points,
                trafo_manager=self.trafo_manager,
                config=CONFIG,
                debug=False,
            )
            apply_reachability_to_points(results)
            after = [
                (bool(getattr(point, "reachable", False)), getattr(point, "reachability_quality", ""))
                for point in self.points
            ]
            if before != after:
                self._update_point_list()
                self._update_point_count_label()
                self._update_selected_label()
            return

        changed = False
        for point in self.points:
            marked = bool(getattr(point, "marked", False))

            if marked:
                reachable = False
            elif workspace_polygon and marker_bounding_radius is not None and polygon_contains_circle is not None:
                try:
                    shape = str(getattr(CONFIG.marker, "shape", "plus"))
                    radius = marker_bounding_radius(
                        shape=shape,
                        marker_size=float(getattr(CONFIG.marker, "size_mm", 10.0)),
                    )
                    reachable = polygon_contains_circle(
                        (float(getattr(point, "x")), float(getattr(point, "y"))),
                        workspace_polygon,
                        radius,
                    )
                except Exception:
                    reachable = False
            else:
                reachable = False

            if bool(getattr(point, "reachable", False)) != reachable:
                try:
                    point.reachable = reachable
                    changed = True
                except Exception:
                    pass
            try:
                quality = "estimated" if reachable else "none"
                if getattr(point, "reachability_quality", "") != quality:
                    point.reachability_quality = quality
                    changed = True
            except Exception:
                pass

        if changed:
            self._update_point_list()
            self._update_point_count_label()
            self._update_selected_label()

    def _update_point_count_label(self) -> None:
        if not hasattr(self, "lbl_point_count"):
            return

        reachable_count = sum(
            1
            for point in self.points
            if bool(getattr(point, "reachable", False)) and not bool(getattr(point, "marked", False))
        )
        marked_count = sum(1 for point in self.points if bool(getattr(point, "marked", False)))
        reachability_label = (
            "erreichbar"
            if self._map_visualization_valid_for_reachability()
            else "voraussichtlich erreichbar"
        )
        self.lbl_point_count.configure(
            text=f"{len(self.points)} Punkte | {reachable_count} {reachability_label} | {marked_count} abgesteckt"
        )

    @staticmethod
    def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
        x, y = point
        inside = False
        j = len(polygon) - 1

        for i in range(len(polygon)):
            xi, yi = polygon[i]
            xj, yj = polygon[j]
            intersect = ((yi > y) != (yj > y)) and (
                x < (xj - xi) * (y - yi) / ((yj - yi) or 1e-12) + xi
            )
            if intersect:
                inside = not inside
            j = i
        return inside

    # --------------------------------------------------
    # Status / Log
    # --------------------------------------------------

    def set_current_action(self, text: str) -> None:
        self.lbl_current_action.configure(text=text)

    def update_status(self) -> None:
        xyz_error = self._state_error_text(self.xyz_state)
        gyro_error = self._state_error_text(self.gyro_state)

        if xyz_error:
            self._set_status_row("xyz", "Fehler", "error")
        else:
            self._set_status_row("xyz", "verbunden" if self.xyz_ready else "getrennt", "ok" if self.xyz_ready else "error")

        if self.tracker_ready:
            self._set_status_row("tracker", "UDP aktiv", "ok")
        else:
            self._set_status_row("tracker", "UDP aus", "error")

        if gyro_error:
            self._set_status_row("gyro", "Fehler", "error")
        else:
            self._set_status_row("gyro", "verbunden" if self.gyro_ready else "getrennt", "ok" if self.gyro_ready else "neutral")

        self._set_status_row(
            "drehmotor",
            "verbunden" if self.drehmotor_ready else "getrennt",
            "ok" if self.drehmotor_ready else "neutral",
        )

        self._set_status_row(
            "homing",
            "erledigt" if self.homing_done else "offen",
            "ok" if self.homing_done else "neutral",
        )
        self._set_status_row(
            "trafo",
            "gültig" if self.trafo_valid else "ungültig",
            "ok" if self.trafo_valid else "error",
        )

        if self.tracker_data_current:
            tracker_data_text = "aktuell"
            tracker_data_state = "ok"
        elif self.tracker_ready:
            tracker_data_text = "wartet"
            tracker_data_state = "warning"
        else:
            tracker_data_text = "keine Daten"
            tracker_data_state = "error"
        self._set_status_row("trackerdaten", tracker_data_text, tracker_data_state)

        self._set_status_row(
            "arn",
            "aktiv" if self.arn_active else "inaktiv",
            "ok" if self.arn_active else "neutral",
        )

        self._update_live_values()

    def _set_status_row(self, key: str, text: str, state: str) -> None:
        colors = {
            "ok": self.COLOR_GREEN,
            "warning": self.COLOR_YELLOW,
            "error": self.COLOR_RED,
            "neutral": "#8a8a8a",
        }
        text_colors = {
            "ok": self.COLOR_TEXT,
            "warning": self.COLOR_TEXT,
            "error": self.COLOR_TEXT,
            "neutral": self.COLOR_MUTED,
        }

        indicator = self.status_indicators.get(key)
        if indicator is not None:
            indicator.configure(text_color=colors.get(state, "#8a8a8a"))

        label = self.status_text_labels.get(key)
        if label is not None:
            label.configure(text=text, text_color=text_colors.get(state, self.COLOR_TEXT))

    def _update_live_values(self) -> None:
        state = self.xyz_state
        self._set_live_value("xyz_x", self._format_mm_component(getattr(state, "x", None)))
        self._set_live_value("xyz_y", self._format_mm_component(getattr(state, "y", None)))
        self._set_live_value("xyz_z", self._format_mm_component(getattr(state, "z", None)))

        self._set_tracker_live_values(
            prefix="tracker_station",
            values=self.tracker_station_xyz,
        )
        self._set_tracker_live_values(
            prefix="tracker_measurement",
            values=self.current_lt_measurement_xyz,
        )

        gyro = self.gyro_state
        self._set_live_value("gyro_angle", self._format_unsigned_positive_value(self._current_gyro_angle_deg(), precision=3, suffix=" °"))
        self._set_live_value("gyro_orientation_lt", self._format_unsigned_positive_value(self._current_gyro_orientation_lt_deg(), precision=3, suffix=" °"))
        self._set_live_value("gyro_drift", self._format_unsigned_positive_value(getattr(gyro, "drift_dps", None), precision=7, suffix=" °/s"))

        self._update_reflector_aiming()
        aim = self.reflector_aim_result
        if aim is None:
            self._set_live_value("arn_distance", "-")
        else:
            self._set_live_value("arn_distance", self._format_mm_component(getattr(aim, "distance_to_tracker_mm", None)))

        self._update_arn_control()
        self._set_live_value("arn_speed_cmd", self._format_signed_value(self.arn_speed_cmd_dps, precision=2, suffix=" °/s"))

    def _update_arn_control(self) -> None:
        """Führt die erste defensive ARN-Regelstufe aus.

        Der Regler gibt nur ein begrenztes GYEMS-Speed-Kommando aus. Sobald
        ARN inaktiv ist oder eine benötigte Bedingung fehlt, wird Speed=0
        gesendet. Dadurch bleibt die Nachführung für den ersten Praxistest
        kontrollierbar.
        """

        if not bool(getattr(self, "arn_active", False)):
            self.arn_speed_cmd_dps = 0.0
            if self._arn_last_sent_speed_dps not in (None, 0.0):
                self._send_arn_speed_command(0.0, force=True)
            return

        ready, reason = self._arn_control_ready()
        if not ready:
            self.arn_speed_cmd_dps = 0.0
            self._send_arn_speed_command(0.0)
            self._log_arn_state_once(f"paused:{reason}", f"Reflektornachführung pausiert: {reason}.")
            return

        error_deg = self.reflector_aim_relative_error_deg
        if error_deg is None:
            self.arn_speed_cmd_dps = 0.0
            self._send_arn_speed_command(0.0)
            self._log_arn_state_once("paused:no_error", "Reflektornachführung pausiert: kein Winkelfehler berechenbar.")
            return

        error = float(error_deg)
        if abs(error) <= self.arn_control_deadband_deg:
            speed = 0.0
        else:
            speed = self.arn_control_kp * error
            speed = max(-self.arn_control_max_speed_dps, min(self.arn_control_max_speed_dps, speed))

        self.arn_speed_cmd_dps = speed
        self._send_arn_speed_command(speed)
        self._log_arn_state_once("active", "Reflektornachführung regelt.")

    def _arn_control_ready(self) -> tuple[bool, str]:
        if self.gyems_worker is None or self.gyems_state is None or not bool(getattr(self.gyems_state, "connected", False)):
            return False, "GYEMS nicht verbunden"
        if not self.tracker_ready:
            return False, "Tracker UDP nicht aktiv"
        if not self.tracker_data_current:
            return False, "Trackerdaten nicht aktuell"
        if self._current_gyro_orientation_lt_deg() is None:
            return False, "Murata-Orientierung nicht verfügbar"
        if self.reflector_aim_reference_bearing_robot_deg is None:
            return False, "Reflektor-Referenz fehlt"
        if self.reflector_aim_result is None:
            return False, "Sollrichtung nicht berechenbar"
        if self._current_gyems_angle_deg() is None:
            return False, "GYEMS-Istwinkel nicht verfügbar"
        return True, "ok"

    def _send_arn_speed_command(self, speed_dps: float, *, force: bool = False) -> None:
        if self.gyems_worker is None:
            return

        speed = float(speed_dps)
        if abs(speed) < 1e-9:
            speed = 0.0

        last = self._arn_last_sent_speed_dps
        now = time.monotonic()
        min_interval_s = float(getattr(self, "arn_command_interval_s", 0.15))
        min_delta_dps = 0.25

        if not force and last is not None:
            if abs(speed - float(last)) < min_delta_dps and (now - self._arn_last_command_time_s) < 1.0:
                return
            if (now - self._arn_last_command_time_s) < min_interval_s:
                return

        try:
            self.gyems_worker.send_command("set_speed", speed_dps=speed)
            self._arn_last_sent_speed_dps = speed
            self._arn_last_command_time_s = now
        except Exception as exc:
            self.log(f"ARN-Speed-Kommando fehlgeschlagen: {exc}")

    def _log_arn_state_once(self, state_key: str, message: str) -> None:
        if self._arn_last_log_state == state_key:
            return
        self._arn_last_log_state = state_key
        self.log(message)

    def _update_reflector_aiming(self) -> None:
        """Berechnet die Anzeige der relativen Reflektornachführung.

        Die absolute Richtung zum Tracker ist nur eine geometrische
        Zwischengröße. Für die Nachführung zählt die Differenz zur
        Referenzausrichtung, die mit "Drehmotor -> Referenz setzen" gespeichert
        wird. Dadurch ist keine mechanische Winkelkalibrierung erforderlich.
        """

        self.reflector_aim_result = None
        self.reflector_aim_relative_target_deg = None
        self.reflector_aim_relative_error_deg = None

        if self.reflector_aim_calculator is None or Point2D is None:
            return

        orientation_lt_deg = self._current_gyro_orientation_lt_deg()
        if orientation_lt_deg is None:
            return

        reflector_xyz = (
            self.current_lt_measurement_xyz
            if self.tracker_data_current
            else self.last_live_reflector_lt_xyz
        )
        if reflector_xyz is None:
            return

        if self.tracker_station_xyz is None:
            self._log_arn_state_once(
                "tracker_station_missing",
                "ARN inaktiv: Es ist kein Lasertracker-Standpunkt geladen.",
            )
            return

        station_xyz = self.tracker_station_xyz

        try:
            aim = self.reflector_aim_calculator.calculate(
                tracker_station_lt=Point2D(float(station_xyz[0]), float(station_xyz[1])),
                reflector_lt=Point2D(float(reflector_xyz[0]), float(reflector_xyz[1])),
                orientation_lt_deg=float(orientation_lt_deg),
                gyems_angle_deg=self._current_gyems_angle_deg(),
            )
            self.reflector_aim_result = aim

            reference_bearing = self.reflector_aim_reference_bearing_robot_deg
            if reference_bearing is None:
                return

            delta_bearing = self._normalize_angle_180(
                float(getattr(aim, "bearing_robot_deg")) - float(reference_bearing)
            )
            target_relative = self._normalize_angle_180(
                self.reflector_aim_direction_sign * delta_bearing
            )
            self.reflector_aim_relative_target_deg = target_relative

            gyems_angle = getattr(aim, "gyems_angle_deg", None)
            if gyems_angle is not None:
                self.reflector_aim_relative_error_deg = self._normalize_angle_180(
                    target_relative - float(gyems_angle)
                )
        except Exception:
            self.reflector_aim_result = None
            self.reflector_aim_relative_target_deg = None
            self.reflector_aim_relative_error_deg = None

    def _update_gyro_orientation_reference_from_trafo(self, *, log_result: bool = False) -> None:
        """Setzt die Orientierungsreferenz aus der aktiven Transformation.

        Die aktive Transformation liefert die Orientierung der Roboter-X-Achse
        im Lasertracker-XY-System. Der Murata-Winkel wird relativ zu diesem
        Zeitpunkt addiert.
        """
        orientation = self._orientation_lt_from_active_trafo()
        if orientation is None:
            self.gyro_lt_reference_orientation_deg = None
            self.gyro_reference_angle_deg = None
            return

        gyro_angle = self._current_gyro_angle_deg()
        if gyro_angle is None:
            gyro_angle = 0.0

        self.gyro_lt_reference_orientation_deg = orientation
        self.gyro_reference_angle_deg = gyro_angle

        if log_result:
            self.log(
                "Murata-Orientierungsreferenz gesetzt: "
                f"Orientierung LT={orientation:.3f} deg, Murata-Winkel={gyro_angle:.3f} deg."
            )

    def _check_trafo_validity_from_gyro(self) -> None:
        """Invalidiert die Transformation, sobald der Murata-Winkel nach der Trafo driftet/dreht."""
        if not bool(getattr(self, "trafo_valid", False)):
            return
        if self.gyro_reference_angle_deg is None:
            return

        current_angle = self._current_gyro_angle_deg()
        if current_angle is None:
            return

        delta_deg = self._normalize_angle_180(float(current_angle) - float(self.gyro_reference_angle_deg))
        threshold_deg = max(float(getattr(self, "trafo_gyro_invalid_threshold_deg", 0.03)), 0.0)

        if abs(delta_deg) <= threshold_deg:
            return

        reason = (
            "Transformation ungültig: "
            f"Murata-Winkeländerung {delta_deg:+.4f} deg "
            f"> {threshold_deg:.4f} deg seit der Transformation."
        )
        self._invalidate_transformation(reason)

    def _invalidate_transformation(self, reason: str) -> None:
        """Setzt nur die aktive Absteck-Transformation ungültig.

        Wichtig: Die Reflektornachführung (ARN) darf dadurch nicht deaktiviert
        werden. Gerade eine Wagenbewegung macht die Transformation ungültig,
        aber die ARN soll den Reflektor während dieser Bewegung weiter zum
        Lasertracker ausrichten.
        """
        reason_text = str(reason).strip() or "Transformation ungültig."

        if self.trafo_manager is not None and hasattr(self.trafo_manager, "invalidate"):
            try:
                self.trafo_manager.invalidate(reason_text)
            except Exception:
                pass

        was_valid = bool(getattr(self, "trafo_valid", False))
        self.trafo_valid = False

        # Murata-/ARN-Referenzen bewusst erhalten:
        # - gyro_lt_reference_orientation_deg und gyro_reference_angle_deg werden
        #   weiter benötigt, um die aktuelle Roboterorientierung aus Murata-Delta
        #   zu bestimmen.
        # - reflector_aim_reference_bearing_robot_deg bleibt die mechanische
        #   Reflektor-Referenz für die ARN.
        # Nur die Absteck-Transformation wird ungültig gesetzt.

        if was_valid:
            self.log(reason_text)
            if bool(getattr(self, "arn_active", False)):
                self.log("Reflektornachführung bleibt aktiv; nur die Absteck-Transformation wurde ungültig.")
        self.set_current_action(reason_text)

    def _orientation_lt_from_active_trafo(self) -> float | None:
        if self.trafo_manager is None or not bool(getattr(self.trafo_manager, "valid", False)):
            return None

        trafo = getattr(self.trafo_manager, "active_trafo", None)
        rotation = getattr(trafo, "rotation", None)
        if rotation is None:
            return None

        try:
            # Roboter +X zeigt nach vorne. Die erste Spalte der Rotationsmatrix
            # ist diese Achse im Lasertracker-System.
            vx = float(rotation[0, 0])
            vy = float(rotation[1, 0])
        except Exception:
            try:
                vx = float(rotation[0][0])
                vy = float(rotation[1][0])
            except Exception:
                return None

        angle = math.degrees(math.atan2(vy, vx))
        return self._normalize_angle_360(angle)

    def _current_gyro_orientation_lt_deg(self) -> float | None:
        if self.gyro_lt_reference_orientation_deg is None or self.gyro_reference_angle_deg is None:
            return None
        if self.gyro_state is None:
            return None

        gyro_angle = self._current_gyro_angle_deg()
        if gyro_angle is None:
            return None

        delta = gyro_angle - self.gyro_reference_angle_deg
        return self._normalize_angle_360(self.gyro_lt_reference_orientation_deg + delta)

    def _current_gyems_angle_deg(self) -> float | None:
        """Liefert den aktuell verwendeten GYEMS-Istwinkel für die Nachführanzeige.

        Nach "Drehmotor -> Referenz setzen" wird der relative Winkel verwendet.
        Falls noch keine Referenz verfügbar ist, wird der absolute Singleturn-Winkel
        angezeigt.
        """
        state = self.gyems_state
        if state is None:
            return None

        relative = getattr(state, "relative_angle_deg", None)
        if relative is not None:
            try:
                return self._normalize_angle_180(float(relative))
            except Exception:
                pass

        angle = getattr(state, "angle_deg", None)
        if angle is None:
            return None
        try:
            return self._normalize_angle_180(float(angle))
        except Exception:
            return None

    def _current_gyro_angle_deg(self) -> float | None:
        """Liefert den Murata-Winkel mit konfigurierbarer Vorzeichenkonvention."""
        if self.gyro_state is None:
            return None
        try:
            direction_sign = float(
                getattr(getattr(CONFIG, "murata", None), "direction_sign", 1.0)
            )
            return direction_sign * float(getattr(self.gyro_state, "angle_deg", 0.0))
        except Exception:
            return None

    @staticmethod
    def _normalize_angle_360(angle_deg: float) -> float:
        value = float(angle_deg) % 360.0
        if value < 0.0:
            value += 360.0
        return value

    @staticmethod
    def _normalize_angle_180(angle_deg: float) -> float:
        return (float(angle_deg) + 180.0) % 360.0 - 180.0

    def _set_live_value(self, key: str, text: str) -> None:
        label = self.live_value_labels.get(key)
        if label is not None:
            label.configure(text=text)

    def _set_tracker_live_values(
            self,
            *,
            prefix: str,
            values: tuple[float, float, float] | None,
    ) -> None:
        if values is None:
            x_text = y_text = z_text = "-"
        else:
            x, y, z = values
            x_text = self._format_coordinate_value(x)
            y_text = self._format_coordinate_value(y)
            z_text = self._format_coordinate_value(z)

        self._set_live_value(f"{prefix}_x", x_text)
        self._set_live_value(f"{prefix}_y", y_text)
        self._set_live_value(f"{prefix}_z", z_text)

    @staticmethod
    def _state_error_text(state: Any | None) -> str:
        if state is None:
            return ""
        error_text = getattr(state, "error_text", None)
        return str(error_text).strip() if error_text else ""

    @staticmethod
    def _format_signed_value(value: Any, *, precision: int, suffix: str = "") -> str:
        if value is None:
            return "-"
        try:
            return f"{float(value):+.{precision}f}{suffix}"
        except Exception:
            return "-"

    @staticmethod
    def _format_mm_component(value: Any) -> str:
        if value is None:
            return "-"
        try:
            return f"{float(value):10.3f} mm"
        except Exception:
            return "-"

    @staticmethod
    def _format_xyz_inline(values: tuple[float, float, float] | None) -> str:
        if values is None:
            return "X=-  Y=-  Z=-"
        x, y, z = values
        return f"X={x:.3f}  Y={y:.3f}  Z={z:.3f}"

    @staticmethod
    def _format_unsigned_positive_value(value: Any, *, precision: int, suffix: str = "") -> str:
        if value is None:
            return "-"
        try:
            return f"{float(value):.{precision}f}{suffix}"
        except Exception:
            return "-"

    @staticmethod
    def _format_coordinate_value(value: Any) -> str:
        if value is None:
            return "-"
        try:
            return f"{float(value):.3f}"
        except Exception:
            return "-"

    @staticmethod
    def _format_xyz(values: tuple[float, float, float] | None) -> str:
        if values is None:
            return "X=-  Y=-  Z=-"
        x, y, z = values
        return f"X={x:.3f}  Y={y:.3f}  Z={z:.3f}"

    @staticmethod
    def _format_xyz_components(values: tuple[float, float, float] | None) -> tuple[str, str, str]:
        if values is None:
            return "X=-", "Y=-", "Z=-"
        x, y, z = values
        return f"X={x:.3f}", f"Y={y:.3f}", f"Z={z:.3f}"

    @staticmethod
    def _format_optional_float(value: Any, *, precision: int = 3, suffix: str = "") -> str:
        if value is None:
            return "-"
        try:
            return f"{float(value):.{precision}f}{suffix}"
        except Exception:
            return "-"

    def _format_config_text(self) -> str:
        if CONFIG is None:
            return "Config: nicht geladen"
        return (
            "Config:\n"
            f"  Datei: {CONFIG_PATH if CONFIG_PATH is not None else '-'}\n"
            f"  XYZ: {CONFIG.xyz.port} @ {CONFIG.xyz.baudrate}\n"
            f"    Z-Homing vor Transformation: "
            f"{'aktiv' if getattr(CONFIG.xyz, 'home_z_before_transformation', True) else 'inaktiv'}\n"
            f"    Z-Homing vor jeder Markierung: "
            f"{'aktiv' if getattr(CONFIG.xyz, 'home_z_before_each_marking', True) else 'inaktiv'}\n"
            f"  Tracker UDP: {CONFIG.tracker.udp_port}\n"
            f"    Punkt-Timeout={CONFIG.tracker.capture_timeout_s:.1f} s\n"
            f"  Murata SCH16T: {getattr(getattr(CONFIG, 'murata', None), 'port', 'COM9')} @ "
            f"{getattr(getattr(CONFIG, 'murata', None), 'baudrate', 115200)}\n"
            f"  GYEMS: {CONFIG.gyems.port} @ {CONFIG.gyems.baudrate}, ID={CONFIG.gyems.motor_id}\n"
            f"  Workspace X/Y/Z:\n"
            f"    X {CONFIG.xyz.x_min:.0f}..{CONFIG.xyz.x_max:.0f}\n"
            f"    Y {CONFIG.xyz.y_min:.0f}..{CONFIG.xyz.y_max:.0f}\n"
            f"    Z {CONFIG.xyz.z_min:.0f}..{CONFIG.xyz.z_max:.0f}\n"
            f"  ARN:\n"
            f"    kp={self.arn_control_kp:.3f}, MaxSpeed={self.arn_control_max_speed_dps:.1f} deg/s, "
            f"Deadband={self.arn_control_deadband_deg:.3f} deg, CmdInterval={self.arn_command_interval_s * 1000.0:.0f} ms, "
            f"DirectionSign={self.reflector_aim_direction_sign:.1f}\n"
            f"  Marker:\n"
            f"    Shape={CONFIG.marker.shape}, Size={CONFIG.marker.size_mm:.3f} mm\n"
            f"    Z_MARK={getattr(CONFIG.marker, 'z_mark_mm', 166.0):.3f} mm\n"
            f"    Z_CLEAR={getattr(CONFIG.marker, 'z_clear_mm', getattr(CONFIG.marker, 'z_mark_mm', 166.0) + 5.0):.3f} mm\n"
            f"    Z_TRAVEL={getattr(CONFIG.marker, 'z_travel_mm', getattr(CONFIG.marker, 'z_mark_mm', 166.0) + 10.0):.3f} mm\n"
            f"  Marker-/Reflektor-Kalibrierwert:\n"
            f"    X={CONFIG.transformation.marker_to_reflector_robot[0]:.3f}\n"
            f"    Y={CONFIG.transformation.marker_to_reflector_robot[1]:.3f}\n"
            f"    Z={CONFIG.transformation.marker_to_reflector_robot[2]:.3f}\n"
            f"  Trafo-Schutz:\n"
            f"    Murata-Grenzwert={getattr(CONFIG.transformation, 'gyro_invalid_threshold_deg', 0.03):.4f} deg\n"
            f"  Trafo-Qualität:\n"
            f"    OK: RMS<={CONFIG.transformation.ok_rms_mm:.3f} mm, "
            f"Max<={CONFIG.transformation.ok_max_residual_mm:.3f} mm\n"
            f"    Maßstab={'frei' if CONFIG.transformation.allow_scale else 'fest 1.0'}, "
            f"max. Abweichung={CONFIG.transformation.max_scale_deviation:.6f}"
        )

    def _config_float(self, section: str, name: str, fallback: float) -> float:
        if CONFIG is None:
            return fallback
        obj = getattr(CONFIG, section, None)
        if obj is None:
            return fallback
        return float(getattr(obj, name, fallback))

    def log(self, text: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        line = f"[{timestamp}] {text}"

        # Das sichtbare Log wurde aus der rechten Statusspalte entfernt.
        # Falls eine aeltere UI-Variante noch self.logbox besitzt, bleibt die
        # Methode rueckwaertskompatibel.
        logbox = getattr(self, "logbox", None)
        if logbox is not None:
            try:
                logbox.insert("end", line + "\n")
                logbox.see("end")
            except Exception:
                pass

        try:
            with self.log_file_path.open("a", encoding="utf-8") as f:
                f.write(line + "\n")
        except Exception:
            pass

    def clear_log(self) -> None:
        # Kein sichtbares Log mehr vorhanden. Die Logdatei bleibt als
        # Protokoll erhalten und wird über Datei -> Log öffnen eingesehen.
        self.set_current_action("Log wird nur als Datei geführt.")

    def save_log_dialog(self) -> None:
        # Log speichern ist in der reduzierten Oberfläche nicht mehr als
        # separater Bedienvorgang vorgesehen. Die aktuelle Logdatei wird
        # laufend geschrieben.
        self.open_log_file()


if __name__ == "__main__":
    ctk.set_appearance_mode("light")
    ctk.set_default_color_theme("blue")

    app = MowerOperatorApp()
    app.mainloop()



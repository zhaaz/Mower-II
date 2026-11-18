"""Steuert Auswahl, Vorschau, Markierung, Kontrollmessung und Ergebnisanzeige."""

# App/dialogs/point_marking_dialog.py

from __future__ import annotations

import math
from dataclasses import dataclass
from datetime import datetime
import queue
import threading
import time
import tkinter as tk
from tkinter import messagebox, ttk
from tkinter.scrolledtext import ScrolledText
from typing import Any, Callable

from config.mower_config import (
    CONFIG,
    update_marker_align_to_tracker_axes,
    update_marker_label_mode,
    update_marker_measure_after_marking,
)
from App.services.point_reachability import (
    PointReachability,
    apply_reachability_to_points,
    evaluate_points_reachability,
    reachable_points_only,
)
from App.services.marking_geometry import check_marking_geometry
from App.dialogs.dialog_keyboard import set_enter_default


StateGetter = Callable[[], Any]
LogFunction = Callable[[str], None]
FinishedCallback = Callable[[], None]
PointsChangedCallback = Callable[[], None]
CheckpointCallback = Callable[[str, str | None], None]

FONT_NORMAL = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SECTION = ("Segoe UI", 11, "bold")
FONT_MONO = ("Consolas", 10)


SelectionFlag = str
SELECTED: SelectionFlag = "[x]"
NOT_SELECTED: SelectionFlag = "[ ]"

LABEL_NONE = "Keine"
LABEL_POINT_NAME = "Punktnummer"
LABEL_REMARK = "Bemerkung"
LABEL_OPTIONS = (LABEL_NONE, LABEL_POINT_NAME, LABEL_REMARK)

AUTO_MEASURE_RETRY_D2D_THRESHOLD_MM = 2.0
AUTO_MEASURE_MAX_ATTEMPTS = 2


@dataclass(frozen=True)
class MarkingOutcome:
    point_name: str
    message: str
    status: str = "other"


def format_marking_summary(outcomes: list[MarkingOutcome]) -> str:
    if not outcomes:
        return ""

    if all(outcome.status == "measured" for outcome in outcomes):
        names = ", ".join(outcome.point_name for outcome in outcomes)
        if len(outcomes) == 1:
            return f"Punkt {names} wurde abgesteckt und gemessen."
        return f"Punkte {names} wurden abgesteckt und gemessen."

    return "\n".join(outcome.message for outcome in outcomes)


def measurement_status_text(point: Any) -> str:
    """Liefert einen von der physischen Markierung getrennten Messstatus."""
    marking_state = str(getattr(point, "marking_state", "") or "")
    if marking_state == "marked_measurement_failed":
        return "Messung fehlgeschlagen"

    if bool(getattr(point, "measured_after_marking", False)):
        if getattr(point, "measurement_valid", None) is False:
            return "gemessen (prüfen)"
        return "gemessen"

    if bool(getattr(point, "marked", False)):
        return "nicht gemessen"
    return "-"


def show_point_marking_dialog(
        *,
        parent: tk.Misc,
        points: list[Any],
        xyz_worker: Any,
        xyz_state_getter: StateGetter,
        trafo_manager: Any,
        tracker_receiver: Any | None = None,
        on_points_changed: PointsChangedCallback | None = None,
        on_finished: FinishedCallback | None = None,
        on_checkpoint: CheckpointCallback | None = None,
        log: LogFunction | None = None,
) -> None:
    """Dialog zum Markieren aktuell erreichbarer Punkte."""

    dialog = PointMarkingDialog(
        parent=parent,
        points=points,
        xyz_worker=xyz_worker,
        xyz_state_getter=xyz_state_getter,
        trafo_manager=trafo_manager,
        tracker_receiver=tracker_receiver,
        on_points_changed=on_points_changed,
        on_finished=on_finished,
        on_checkpoint=on_checkpoint,
        external_log=log,
    )
    dialog.show()


class PointMarkingDialog:
    def __init__(
            self,
            *,
            parent: tk.Misc,
            points: list[Any],
            xyz_worker: Any,
            xyz_state_getter: StateGetter,
            trafo_manager: Any,
            tracker_receiver: Any | None = None,
            on_points_changed: PointsChangedCallback | None = None,
            on_finished: FinishedCallback | None = None,
            on_checkpoint: CheckpointCallback | None = None,
            external_log: LogFunction | None = None,
    ) -> None:
        self.parent = parent
        self.points = points
        self.xyz_worker = xyz_worker
        self.xyz_state_getter = xyz_state_getter
        self.trafo_manager = trafo_manager
        self.tracker_receiver = tracker_receiver
        self.on_points_changed = on_points_changed
        self.on_finished = on_finished
        self.on_checkpoint = on_checkpoint
        self.external_log = external_log

        # Queue und Laufzeit-Flags müssen vor der ersten Logausgabe existieren.
        # Die Reachability-Auswertung kann über self.log bereits Debugausgaben schreiben.
        self.gui_queue: queue.Queue[tuple[str, Any]] = queue.Queue()
        self.abort_event = threading.Event()
        self.workflow_thread: threading.Thread | None = None
        self.workflow_running = False
        self.closed = False

        all_results = evaluate_points_reachability(
            points=self.points,
            trafo_manager=self.trafo_manager,
            config=CONFIG,
            log=self.log,
            debug=True,
        )
        apply_reachability_to_points(all_results)
        self.reachable_results = reachable_points_only(all_results)

        if self.on_points_changed:
            self.on_points_changed()

        self.result_by_iid: dict[str, PointReachability] = {}
        self.selected_iids: set[str] = set()
        configured_label_mode = str(
            getattr(CONFIG.marker, "label_mode", LABEL_POINT_NAME)
        )
        if configured_label_mode not in LABEL_OPTIONS:
            configured_label_mode = LABEL_POINT_NAME
        self.label_mode_var = tk.StringVar(value=configured_label_mode)
        self.align_to_tracker_axes_var = tk.BooleanVar(
            value=bool(getattr(CONFIG.marker, "align_to_tracker_axes", False))
        )
        self.measure_after_marking_var = tk.BooleanVar(
            value=bool(getattr(CONFIG.marker, "measure_after_marking", False))
        )

        self.window = tk.Toplevel(parent)
        self.window.title("Punkte markieren")
        self.window.minsize(900, 580)
        self.window.transient(parent)
        self.window.grab_set()

        _center_window(parent, self.window, 1040, 640)

        self._configure_styles()
        self._build_ui()
        self._populate_table()
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _event: self.close())
        self.window.bind("<Return>", self._close_default_with_return)

    def show(self) -> None:
        self.window.after(100, self.process_gui_queue)
        # Nach dem vollständigen Anzeigen erhält nicht die Tabelle, sondern
        # Schließen den Fokus. Damit ist die Standardaktion auch sichtbar.
        self.window.after(200, self._focus_close_default)

    def _focus_close_default(self) -> None:
        if not self.closed and not self.workflow_running:
            self.btn_close.focus_force()

    def _close_default_with_return(self, _event: tk.Event) -> str | None:
        """Schließt den inaktiven Absteckdialog mit Enter."""
        if (
            not self.workflow_running
            and str(self.btn_close.cget("state")) == "normal"
            and str(self.btn_close.cget("text")) == "Schließen"
        ):
            self.btn_close.invoke()
            return "break"
        return None

    # --------------------------------------------------
    # UI
    # --------------------------------------------------

    def _configure_styles(self) -> None:
        style = ttk.Style(self.window)
        style.configure("PointMarking.TLabel", font=FONT_NORMAL)
        style.configure("PointMarkingBold.TLabel", font=FONT_BOLD)
        style.configure("PointMarking.TButton", font=FONT_NORMAL, padding=(8, 4))
        style.configure("PointMarking.TLabelframe.Label", font=FONT_SECTION)
        style.configure("PointMarking.Treeview", font=FONT_NORMAL, rowheight=25)
        style.configure("PointMarking.Treeview.Heading", font=FONT_BOLD)

    def _build_ui(self) -> None:
        root = ttk.Frame(self.window, padding=12)
        root.grid(row=0, column=0, sticky="nsew")

        self.window.grid_rowconfigure(0, weight=1)
        self.window.grid_columnconfigure(0, weight=1)
        root.grid_columnconfigure(0, weight=1)
        root.grid_rowconfigure(2, weight=1, minsize=120)

        status_frame = ttk.LabelFrame(root, text="Status", padding=10, style="PointMarking.TLabelframe")
        status_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        status_frame.grid_columnconfigure(1, weight=1)

        self.marking_status_var = tk.StringVar(value="Bereit zur Absteckung.")
        self.marking_progress_var = tk.DoubleVar(value=0.0)
        self.marking_progress_text_var = tk.StringVar(value="0/0 Punkte abgesteckt")

        ttk.Label(status_frame, text="Aktueller Schritt:", style="PointMarking.TLabel").grid(
            row=0, column=0, padx=(0, 8), sticky="w"
        )
        ttk.Label(status_frame, textvariable=self.marking_status_var, style="PointMarking.TLabel").grid(
            row=0, column=1, columnspan=2, sticky="w"
        )
        ttk.Label(status_frame, text="Fortschritt:", style="PointMarking.TLabel").grid(
            row=1, column=0, padx=(0, 8), pady=(8, 0), sticky="w"
        )
        self.marking_progressbar = ttk.Progressbar(
            status_frame,
            orient="horizontal",
            mode="determinate",
            maximum=1.0,
            variable=self.marking_progress_var,
        )
        self.marking_progressbar.grid(row=1, column=1, pady=(8, 0), sticky="ew")
        ttk.Label(status_frame, textvariable=self.marking_progress_text_var, style="PointMarking.TLabel").grid(
            row=1, column=2, padx=(8, 0), pady=(8, 0), sticky="e"
        )

        label_frame = ttk.LabelFrame(root, text="Beschriftung", padding=10, style="PointMarking.TLabelframe")
        label_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        label_frame.grid_columnconfigure(1, weight=1)

        ttk.Label(label_frame, text="Beschriftung:", style="PointMarking.TLabel").grid(
            row=0, column=0, padx=(0, 8), sticky="w"
        )
        self.label_mode_combo = ttk.Combobox(
            label_frame,
            textvariable=self.label_mode_var,
            values=LABEL_OPTIONS,
            state="readonly",
            width=24,
            font=FONT_NORMAL,
        )
        self.label_mode_combo.grid(row=0, column=1, sticky="w")
        self.label_mode_combo.bind(
            "<<ComboboxSelected>>",
            self.on_label_mode_changed,
        )
        ttk.Label(
            label_frame,
            text="Bemerkung wird nur verwendet, wenn sie in der Punktdatei vorhanden ist.",
            style="PointMarking.TLabel",
        ).grid(row=1, column=0, columnspan=2, pady=(6, 0), sticky="w")

        ttk.Checkbutton(
            label_frame,
            text="Markierungen an LT-X-Achse ausrichten",
            variable=self.align_to_tracker_axes_var,
            command=self.on_align_to_tracker_axes_changed,
        ).grid(row=2, column=0, columnspan=2, pady=(8, 0), sticky="w")

        self.measure_after_marking_check = ttk.Checkbutton(
            label_frame,
            text="Nach dem Markieren automatisch messen",
            variable=self.measure_after_marking_var,
            command=self.on_measure_after_marking_changed,
        )
        self.measure_after_marking_check.grid(row=3, column=0, columnspan=2, pady=(4, 0), sticky="w")

        table_frame = ttk.LabelFrame(root, text="Markierbare Punkte", padding=8, style="PointMarking.TLabelframe")
        table_frame.grid(row=2, column=0, sticky="nsew", pady=(0, 10))
        table_frame.grid_rowconfigure(0, weight=1)
        table_frame.grid_columnconfigure(0, weight=1)

        columns = ("selected", "name", "status", "measurement", "marker", "remark")
        self.tree = ttk.Treeview(
            table_frame,
            columns=columns,
            show="headings",
            selectmode="browse",
            height=4,
            style="PointMarking.Treeview",
        )
        self.tree.heading("selected", text="Auswahl")
        self.tree.heading("name", text="Punktname")
        self.tree.heading("status", text="Status")
        self.tree.heading("measurement", text="Messstatus")
        self.tree.heading("marker", text="Markierung")
        self.tree.heading("remark", text="Bemerkung")
        self.tree.column("selected", width=90, stretch=False, anchor="center")
        self.tree.column("name", width=170, stretch=True, anchor="w")
        self.tree.column("status", width=120, stretch=False, anchor="w")
        self.tree.column("measurement", width=170, stretch=False, anchor="w")
        self.tree.column("marker", width=130, stretch=False, anchor="w")
        self.tree.column("remark", width=180, stretch=True, anchor="w")
        self.tree.grid(row=0, column=0, sticky="nsew")
        self.tree.bind("<ButtonRelease-1>", self.on_table_click)
        self.tree.bind("<space>", self.on_space_toggle)

        scrollbar = ttk.Scrollbar(table_frame, orient="vertical", command=self.tree.yview)
        scrollbar.grid(row=0, column=1, sticky="ns")
        self.tree.configure(yscrollcommand=scrollbar.set)

        log_frame = ttk.LabelFrame(root, text="Log", padding=8, style="PointMarking.TLabelframe")
        log_frame.grid(row=3, column=0, sticky="nsew", pady=(0, 10))
        log_frame.grid_columnconfigure(0, weight=1)
        log_frame.grid_rowconfigure(0, weight=1)

        self.textbox = ScrolledText(
            log_frame,
            wrap="word",
            height=9,
            font=FONT_MONO,
            background="#ffffff",
            foreground="#111111",
        )
        self.textbox.grid(row=0, column=0, sticky="nsew")

        button_frame = ttk.Frame(root)
        button_frame.grid(row=4, column=0, sticky="ew")
        for col in range(4):
            button_frame.grid_columnconfigure(col, weight=1)

        self.btn_close = ttk.Button(
            button_frame,
            text="Schließen",
            command=self.close,
            style="PointMarking.TButton",
        )
        self.btn_close.grid(row=0, column=0, padx=(0, 6), sticky="ew")

        self.btn_preview = ttk.Button(
            button_frame,
            text="Absteckposition anzeigen",
            command=self.preview_selected_point,
            style="PointMarking.TButton",
        )
        self.btn_preview.grid(row=0, column=1, padx=6, sticky="ew")

        self.btn_selected = ttk.Button(
            button_frame,
            text="Ausgewählte markieren",
            command=self.mark_selected_points,
            style="PointMarking.TButton",
        )
        self.btn_selected.grid(row=0, column=2, padx=6, sticky="ew")

        self.btn_all = ttk.Button(
            button_frame,
            text="Alle markierbaren markieren",
            command=self.mark_all_markable_points,
            style="PointMarking.TButton",
        )
        self.btn_all.grid(row=0, column=3, padx=(6, 0), sticky="ew")

    def _populate_table(self) -> None:
        for item in self.tree.get_children():
            self.tree.delete(item)

        self.result_by_iid.clear()
        self.selected_iids.clear()

        for index, result in enumerate(self.reachable_results):
            iid = str(index)
            # Neue Punkte werden vorausgewählt. Bereits markierte Punkte sind
            # jederzeit erneut auswählbar, aber nicht unbeabsichtigt aktiv.
            is_selected = not bool(getattr(result, "marked", False))
            self.result_by_iid[iid] = result

            if is_selected:
                self.selected_iids.add(iid)

            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    SELECTED if is_selected else NOT_SELECTED,
                    result.name,
                    result.status_text,
                    measurement_status_text(result.point),
                    self.marker_text_for_point(result.point),
                    self.remark_for_point(result.point),
                ),
            )

        self.update_buttons()
        self.log("Punktmarkierdialog geöffnet.")

    def update_buttons(self) -> None:
        selected_markable_count = sum(
            iid in self.selected_iids and self._result_can_be_marked(self.result_by_iid[iid])
            for iid in self.result_by_iid
        )
        has_selected_markable = selected_markable_count > 0
        has_markable = any(self._result_can_be_marked(result) for result in self.reachable_results)

        state_selected = "normal" if has_selected_markable and not self.workflow_running else "disabled"
        state_preview = "normal" if selected_markable_count == 1 and not self.workflow_running else "disabled"
        state_all = "normal" if has_markable and not self.workflow_running else "disabled"
        state_close = "normal"
        close_text = "Abbrechen" if self.workflow_running else "Schließen"

        self.btn_selected.configure(state=state_selected)
        self.btn_preview.configure(state=state_preview)
        self.btn_all.configure(state=state_all)
        self.btn_close.configure(state=state_close, text=close_text)
        try:
            self.label_mode_combo.configure(state="disabled" if self.workflow_running else "readonly")
            self.measure_after_marking_check.configure(state="disabled" if self.workflow_running else "normal")
        except Exception:
            pass

    def _result_can_be_marked(self, result: PointReachability) -> bool:
        return True

    def on_table_click(self, event: tk.Event) -> None:
        if self.workflow_running:
            return

        iid = self.tree.identify_row(event.y)
        column = self.tree.identify_column(event.x)

        if iid and column == "#1":
            self.toggle_iid(iid)

    def on_space_toggle(self, _event: tk.Event) -> str:
        if self.workflow_running:
            return "break"

        selection = self.tree.selection()
        if selection:
            self.toggle_iid(selection[0])
        return "break"

    def toggle_iid(self, iid: str) -> None:
        if iid not in self.result_by_iid:
            return

        if iid in self.selected_iids:
            self.selected_iids.remove(iid)
            flag = NOT_SELECTED
        else:
            self.selected_iids.add(iid)
            flag = SELECTED

        result = self.result_by_iid[iid]
        self.tree.item(
            iid,
            values=(
                flag,
                result.name,
                result.status_text,
                measurement_status_text(result.point),
                self.marker_text_for_point(result.point),
                self.remark_for_point(result.point),
            ),
        )
        self.update_buttons()

    # --------------------------------------------------
    # Marking workflow
    # --------------------------------------------------

    def preview_selected_point(self) -> None:
        if self.workflow_running:
            return
        selected_results = [
            self.result_by_iid[iid]
            for iid in self.result_by_iid
            if iid in self.selected_iids
        ]
        if len(selected_results) != 1:
            messagebox.showinfo(
                "Absteckposition anzeigen",
                "Bitte genau einen Punkt auswählen.",
                parent=self.window,
            )
            return

        try:
            self._validate_runtime_state()
            self._validated_marker_z_heights()
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror("Absteckposition anzeigen", str(exc), parent=self.window)
            return

        self.workflow_running = True
        self.abort_event.clear()
        self.update_buttons()
        self._set_marking_progress(
            completed=0,
            total=0,
            status="Absteckposition wird angefahren.",
        )
        result = selected_results[0]
        self.log(f"Absteckposition anzeigen: {result.name}.")
        self.workflow_thread = threading.Thread(
            target=self._preview_thread_main,
            args=(result,),
            daemon=True,
        )
        self.workflow_thread.start()

    def _preview_thread_main(self, result: PointReachability) -> None:
        release_event = threading.Event()
        decision = {"action": "cancel"}
        outcomes: list[MarkingOutcome] = []
        try:
            self._validate_runtime_state()
            refreshed = evaluate_points_reachability(
                points=[result.point],
                trafo_manager=self.trafo_manager,
                config=CONFIG,
                log=self.log,
                debug=True,
            )[0]
            if not refreshed.reachable:
                raise RuntimeError(
                    f"{result.name} ist nicht mehr erreichbar: {refreshed.reason}"
                )

            z_mark_mm, z_clear_mm, z_travel_mm = self._validated_marker_z_heights()
            feedrate_xy = float(getattr(CONFIG.xyz, "default_feedrate", 3000.0))
            feedrate_z = float(getattr(CONFIG.xyz, "feedrate_z", 900.0))
            self.send_robot_command(
                "move_absolute",
                timeout_s=60.0,
                z=z_travel_mm,
                feedrate=feedrate_z,
            )
            self.send_robot_command(
                "move_absolute",
                timeout_s=120.0,
                x=float(refreshed.robot_x),
                y=float(refreshed.robot_y),
                feedrate=feedrate_xy,
            )
            self.send_robot_command(
                "move_absolute",
                timeout_s=60.0,
                z=z_clear_mm,
                feedrate=feedrate_z,
            )
            self.log(
                f"{result.name}: Absteckposition erreicht; Stift auf Z_CLEAR abgesenkt."
            )
            self.gui_queue.put(("preview_ready", (result, release_event, decision)))
            while not release_event.wait(0.1):
                self.check_abort()

            if decision["action"] == "point_only":
                self.send_robot_command(
                    "move_absolute",
                    timeout_s=60.0,
                    z=z_mark_mm,
                    feedrate=feedrate_z,
                )
                try:
                    result.point.marked = True
                except Exception:
                    pass
                self._increment_marking_count(result.point)
                self._clear_mark_measurement(result.point)
                self._set_marking_state(result.point, "completed")
                self._checkpoint(
                    f"{result.name}: nur Punkt markiert",
                    None,
                )
                outcomes.append(
                    MarkingOutcome(
                        result.name,
                        f"{result.name}: nur Punkt abgesteckt",
                        "marked_only",
                    )
                )
                self.gui_queue.put(("points_changed", None))
        except InterruptedError:
            self.log("Positionsanzeige abgebrochen.")
        except Exception as exc:
            self.log(f"FEHLER bei Positionsanzeige: {exc}")
            self.gui_queue.put(("error", str(exc)))
        finally:
            try:
                _, _, z_travel_mm = self._validated_marker_z_heights()
                feedrate = float(getattr(CONFIG.xyz, "feedrate_z", 900.0))
                self.send_robot_command(
                    "move_absolute",
                    timeout_s=60.0,
                    z=z_travel_mm,
                    feedrate=feedrate,
                )
                self.log("Positionsanzeige beendet: Stift auf Z_TRAVEL angehoben.")
            except Exception as exc:
                self.log(f"WARNUNG: Stift konnte nicht auf Z_TRAVEL angehoben werden: {exc}")
            self.gui_queue.put(
                (
                    "workflow_finished",
                    {
                        "kind": "preview",
                        "action": decision["action"],
                        "result": result,
                        "outcomes": outcomes,
                    },
                )
            )

    def mark_selected_points(self) -> None:
        selected_results = [
            self.result_by_iid[iid]
            for iid in self.result_by_iid
            if iid in self.selected_iids and self._result_can_be_marked(self.result_by_iid[iid])
        ]
        self.start_marking(selected_results)

    def mark_all_markable_points(self) -> None:
        selected_results = [
            result for result in self.reachable_results
            if self._result_can_be_marked(result)
        ]
        self.start_marking(selected_results)

    def start_marking(self, selected_results: list[PointReachability]) -> None:
        if self.workflow_running:
            return

        if not selected_results:
            messagebox.showinfo("Punkte markieren", "Keine markierbaren Punkte ausgewählt.", parent=self.window)
            return

        if not self._confirm_remarking_if_needed(selected_results):
            self.log("Markierung abgebrochen: erneutes Markieren nicht bestätigt.")
            return

        try:
            z_mark_mm, z_clear_mm, z_travel_mm = self._validated_marker_z_heights()
            if self.measure_after_marking_var.get():
                self._validate_tracker_measurement_ready()
        except (ValueError, RuntimeError) as exc:
            messagebox.showerror("Punkte markieren", str(exc), parent=self.window)
            self.log(f"Markierung nicht gestartet: {exc}")
            return

        self.workflow_running = True
        self.abort_event.clear()
        self.update_buttons()
        self._set_marking_progress(
            completed=0,
            total=len(selected_results),
            status="Absteckung wird vorbereitet.",
        )
        self.log(f"Markierung gestartet: {len(selected_results)} Punkt(e).")
        self.log(f"Beschriftung: {self.label_mode_var.get()}")
        if self.align_to_tracker_axes_var.get():
            self.log("Markierausrichtung: LT-X-Achse + Marker-Winkeloffset.")
        else:
            self.log("Markierausrichtung: Roboter-XY / fester Marker-Winkel.")
        self.log(
            f"Markierhöhen geprüft: Z_MARK={z_mark_mm:.3f} mm, "
            f"Z_CLEAR={z_clear_mm:.3f} mm, Z_TRAVEL={z_travel_mm:.3f} mm"
        )
        if self.measure_after_marking_var.get():
            self.log("Automatische Kontrollmessung: aktiv, Messung über oberen Reflektor.")
        else:
            self.log("Automatische Kontrollmessung: inaktiv.")

        self.workflow_thread = threading.Thread(
            target=self._marking_thread_main,
            args=(selected_results,),
            daemon=True,
        )
        self.workflow_thread.start()

    def _confirm_remarking_if_needed(self, selected_results: list[PointReachability]) -> bool:
        marked_results = [result for result in selected_results if bool(getattr(result, "marked", False))]
        if not marked_results:
            return True

        names = ", ".join(result.name for result in marked_results[:10])
        if len(marked_results) > 10:
            names += f", ... ({len(marked_results)} Punkte)"

        return bool(messagebox.askyesno(
            "Punkte erneut markieren",
            "Es sind bereits markierte Punkte ausgewählt.\n\n"
            f"Diese Punkte werden erneut markiert:\n{names}\n\n"
            "Vorhandene automatische Kontrollmesswerte werden ersetzt. "
            "Wenn die automatische Kontrollmessung deaktiviert ist, werden alte Kontrollmesswerte am Punkt gelöscht.\n\n"
            "Fortfahren?",
            parent=self.window,
        ))

    def _marking_thread_main(self, selected_results: list[PointReachability]) -> None:
        outcomes: list[MarkingOutcome] = []
        marked_count = 0
        try:
            total = len(selected_results)
            for index, result in enumerate(selected_results, start=1):
                self.check_abort()
                self._validate_runtime_state()
                self.gui_queue.put(
                    ("marking_progress", (marked_count, total, f"{result.name} wird abgesteckt."))
                )

                refreshed = evaluate_points_reachability(
                    points=[result.point],
                    trafo_manager=self.trafo_manager,
                    config=CONFIG,
                    log=self.log,
                    debug=True,
                )[0]

                if not refreshed.reachable:
                    self.log(f"{result.name}: wird übersprungen, nicht mehr erreichbar ({refreshed.reason}).")
                    outcomes.append(
                        MarkingOutcome(
                            result.name,
                            f"{result.name}: nicht abgesteckt – nicht mehr erreichbar",
                            "skipped",
                        )
                    )
                    self.gui_queue.put(
                        ("marking_progress", (marked_count, total, f"{result.name}: nicht erreichbar."))
                    )
                    continue

                was_marked = bool(getattr(result.point, "marked", False))
                label_text = self.get_label_for_point(result.point)
                label_info = label_text if label_text else "ohne Beschriftung"
                marker_angle_deg = self._marker_angle_deg()
                marker_shape = self.marker_shape_for_point(result.point)
                geometry = check_marking_geometry(
                    x=float(refreshed.robot_x),
                    y=float(refreshed.robot_y),
                    shape=marker_shape,
                    marker_size=float(CONFIG.marker.size_mm),
                    angle_deg=marker_angle_deg,
                    x_min=float(CONFIG.xyz.x_min),
                    x_max=float(CONFIG.xyz.x_max),
                    y_min=float(CONFIG.xyz.y_min),
                    y_max=float(CONFIG.xyz.y_max),
                    text=label_text,
                    text_height=float(getattr(CONFIG.marker, "text_height_mm", 8.0)),
                )
                if not geometry.shape_fits:
                    self.log(
                        f"{result.name}: wird übersprungen; Markierungsform ist nicht vollständig möglich "
                        f"({geometry.shape_reason})."
                    )
                    outcomes.append(MarkingOutcome(
                        result.name,
                        f"{result.name}: nicht abgesteckt – Markierungsform außerhalb des Arbeitsraums",
                        "skipped",
                    ))
                    continue
                if label_text and not geometry.text_fits:
                    action = self._wait_for_text_overflow_decision(result.name, geometry.text_reason)
                    if action == "without_text":
                        self.log(f"{result.name}: Text passt nicht; Markierung wird ohne Zusatzinfo ausgeführt.")
                        label_text = ""
                        label_info = "ohne Beschriftung"
                    else:
                        self.log(f"{result.name}: Markierung wegen zu großer Beschriftung übersprungen.")
                        outcomes.append(MarkingOutcome(
                            result.name,
                            f"{result.name}: übersprungen – Markierung mit Text nicht möglich",
                            "skipped",
                        ))
                        continue
                self.log(f"{index}/{total}: markiere {result.name} ({label_info}).")
                self.log(f"Markierwinkel: {marker_angle_deg:.3f} deg")
                z_mark_mm, z_clear_mm, z_travel_mm = self._validated_marker_z_heights()
                self.log(
                    f"Markierhöhen: Z_MARK={z_mark_mm:.3f} mm, "
                    f"Z_CLEAR={z_clear_mm:.3f} mm, Z_TRAVEL={z_travel_mm:.3f} mm"
                )

                self._set_marking_state(result.point, "in_progress")
                self._checkpoint(f"Markierung {result.name} gestartet", result.name)

                try:
                    self.send_robot_command(
                        "mark_point",
                        timeout_s=240.0,
                        x=float(refreshed.robot_x),
                        y=float(refreshed.robot_y),
                        label=label_text,
                        marker_size=CONFIG.marker.size_mm,
                        marker_shape=marker_shape,
                        text_height=float(getattr(CONFIG.marker, "text_height_mm", 8.0)),
                        angle_deg=marker_angle_deg,
                        z_mark_mm=z_mark_mm,
                        z_clear_mm=z_clear_mm,
                        z_travel_mm=z_travel_mm,
                    )
                except Exception as exc:
                    self._set_marking_state(result.point, "uncertain", error=str(exc))
                    self._checkpoint(f"Markierung {result.name}: Status unklar", result.name)
                    raise

                try:
                    result.point.marked = True
                except Exception:
                    pass

                self._increment_marking_count(result.point)
                marked_count += 1
                self._set_marking_state(result.point, "marked")
                self._checkpoint(f"Markierung {result.name} physisch abgeschlossen", None)
                if was_marked:
                    self.log(f"{result.name}: bereits markierter Punkt wurde erneut markiert.")

                try:
                    if self.measure_after_marking_var.get():
                        self.gui_queue.put(
                            (
                                "marking_progress",
                                (
                                    marked_count,
                                    total,
                                    f"{result.name}: abgesteckt. Messposition wird angefahren.",
                                ),
                            )
                        )
                        measure_z_mm = self.move_to_measurement_position(
                            x=float(refreshed.robot_x),
                            y=float(refreshed.robot_y),
                            name=result.name,
                        )
                        try:
                            # Erst jetzt steht der Roboter auf der Messposition;
                            # erst ab diesem Zeitpunkt beginnt die Stable-Point-
                            # Kontrollmessung tatsächlich.
                            self.gui_queue.put(
                                ("marking_progress", (marked_count, total, f"{result.name}: Kontrollmessung läuft."))
                            )
                            self.measure_marked_point(result.point, result.name, measure_z_mm=measure_z_mm)
                        finally:
                            self.move_to_z_travel_after_measurement(result.name)
                    elif was_marked:
                        self._clear_mark_measurement(result.point)
                        self.log(f"{result.name}: alte Kontrollmesswerte gelöscht, da automatische Messung inaktiv ist.")
                except Exception as exc:
                    self._set_marking_state(
                        result.point,
                        "marked_measurement_failed",
                        error=str(exc),
                    )
                    self._checkpoint(
                        f"Markierung {result.name} abgeschlossen, Kontrollmessung fehlgeschlagen",
                        None,
                    )
                    self.log(f"{result.name}: markiert, Messung nicht möglich: {exc}")
                    outcomes.append(
                        MarkingOutcome(
                            result.name,
                            f"{result.name}: abgesteckt, Messung nicht möglich",
                            "measurement_failed",
                        )
                    )
                    self.gui_queue.put(("points_changed", None))
                    self.gui_queue.put(
                        ("marking_progress", (marked_count, total, f"{result.name}: abgesteckt, Messung nicht möglich."))
                    )
                    continue

                self._set_marking_state(result.point, "completed")
                self._checkpoint(f"Markierung {result.name} vollständig abgeschlossen", None)
                self.log(f"{result.name}: markiert.")
                if self.measure_after_marking_var.get():
                    outcomes.append(
                        MarkingOutcome(
                            result.name,
                            f"{result.name}: abgesteckt und gemessen",
                            "measured",
                        )
                    )
                else:
                    outcomes.append(
                        MarkingOutcome(
                            result.name,
                            f"{result.name}: abgesteckt",
                            "marked",
                        ),
                    )
                self.gui_queue.put(("points_changed", None))
                self.gui_queue.put(
                    ("marking_progress", (marked_count, total, f"{result.name}: abgesteckt."))
                )

            self.log("Markierung abgeschlossen.")
            self.gui_queue.put(
                (
                    "marking_progress",
                    (marked_count, total, f"Absteckung abgeschlossen: {marked_count}/{total} Punkte abgesteckt."),
                )
            )

        except InterruptedError:
            self.log("Markierung abgebrochen.")
            outcomes.append(
                MarkingOutcome(
                    "",
                    "Absteckung durch Bedienperson abgebrochen",
                    "aborted",
                )
            )
        except Exception as exc:
            self.log(f"FEHLER: {exc}")
            self.gui_queue.put(("error", str(exc)))
        finally:
            self.gui_queue.put(
                ("workflow_finished", {"kind": "marking", "outcomes": outcomes})
            )

    def on_align_to_tracker_axes_changed(self) -> None:
        enabled = bool(self.align_to_tracker_axes_var.get())
        CONFIG.marker.align_to_tracker_axes = enabled
        try:
            update_marker_align_to_tracker_axes(enabled)
            self.log(
                "Markierausrichtung gespeichert: "
                + ("LT-X-Achse" if enabled else "Roboter-XY / fester Winkel")
            )
        except Exception as exc:
            self.log(f"FEHLER beim Speichern der Markierausrichtung: {exc}")
            messagebox.showerror("Punkte markieren", str(exc), parent=self.window)

    def on_label_mode_changed(self, _event: tk.Event | None = None) -> None:
        label_mode = self.label_mode_var.get()
        CONFIG.marker.label_mode = label_mode
        try:
            update_marker_label_mode(label_mode)
            self.log(f"Beschriftung gespeichert: {label_mode}")
        except Exception as exc:
            self.log(f"FEHLER beim Speichern der Beschriftung: {exc}")
            messagebox.showerror("Punkte markieren", str(exc), parent=self.window)


    def on_measure_after_marking_changed(self) -> None:
        enabled = bool(self.measure_after_marking_var.get())
        CONFIG.marker.measure_after_marking = enabled
        try:
            update_marker_measure_after_marking(enabled)
            self.log(
                "Automatische Kontrollmessung gespeichert: "
                + ("aktiv" if enabled else "inaktiv")
            )
        except Exception as exc:
            self.log(f"FEHLER beim Speichern der Kontrollmessung: {exc}")
            messagebox.showerror("Punkte markieren", str(exc), parent=self.window)

    def _validate_tracker_measurement_ready(self) -> None:
        if self.tracker_receiver is None:
            raise RuntimeError("Automatische Messung ist aktiv, aber kein LasertrackerReceiver ist verfügbar.")
        if not bool(getattr(self.tracker_receiver, "running", False)):
            raise RuntimeError("Automatische Messung ist aktiv, aber der Lasertracker-Empfang läuft nicht.")
        if not hasattr(self.tracker_receiver, "capture_stable_point"):
            raise RuntimeError("Automatische Messung ist aktiv, aber capture_stable_point ist nicht verfügbar.")
        self._marker_to_reflector_lt_vector()

    def move_to_measurement_position(self, *, x: float, y: float, name: str) -> float:
        """Fährt auf Z_TRAVEL zur Punktmitte und misst ohne Z-Absenkung.

        Nach der Markierung wird Z_TRAVEL explizit bestätigt, dann ausschließlich
        XY auf die Punktmitte gefahren. Die Stable-Point-Aufnahme erfolgt auf
        Z_TRAVEL; die Reflektor-Messrechnung verwendet anschließend den
        kalibrierten marker_to_reflector-Vektor.
        """

        _z_mark_mm, _z_clear_mm, z_travel_mm = self._validated_marker_z_heights()
        z_measure_mm = z_travel_mm
        feedrate_xy = float(getattr(CONFIG.xyz, "default_feedrate", 3000.0))
        feedrate_z = float(getattr(CONFIG.xyz, "feedrate_z", 900.0))
        tolerance_mm = float(getattr(CONFIG.xyz, "tolerance_mm", 0.05))

        self.log(
            f"{name}: Kontrollmessung vorbereiten – bestätige zuerst "
            f"Z_TRAVEL={z_travel_mm:.3f} mm."
        )
        self.send_robot_command(
            "move_absolute_verified",
            timeout_s=120.0,
            z=z_travel_mm,
            feedrate=feedrate_z,
            tolerance_mm=tolerance_mm,
        )

        self.log(
            f"{name}: fahre auf Z_TRAVEL zur Punktmitte "
            f"X={x:.3f}, Y={y:.3f}."
        )
        self.send_robot_command(
            "move_absolute_verified",
            timeout_s=180.0,
            x=x,
            y=y,
            feedrate=feedrate_xy,
            tolerance_mm=tolerance_mm,
        )
        self.log(
            f"{name}: Punktmitte auf Z_TRAVEL erreicht; "
            "Stable-Point-Kontrollmessung beginnt ohne Z-Absenkung."
        )
        return z_measure_mm

    def move_to_z_travel_after_measurement(self, name: str) -> None:
        try:
            z_travel = float(getattr(CONFIG.marker, "z_travel_mm", 176.0))
            feedrate = float(getattr(CONFIG.xyz, "feedrate_z", 900.0))
            self.send_robot_command(
                "move_absolute",
                timeout_s=120.0,
                z=z_travel,
                feedrate=feedrate,
            )
            self.log(
                f"{name}: Kontrollmessposition wird verlassen; "
                f"Z_TRAVEL={z_travel:.3f} mm ist angefahren."
            )
        except Exception as exc:
            self.log(f"{name}: Z_TRAVEL nach Kontrollmessung konnte nicht angefahren werden: {exc}")

    def measure_marked_point(self, point: Any, name: str, *, measure_z_mm: float) -> None:
        self._validate_tracker_measurement_ready()

        best_result: dict[str, Any] | None = None
        threshold_mm = AUTO_MEASURE_RETRY_D2D_THRESHOLD_MM
        max_attempts = AUTO_MEASURE_MAX_ATTEMPTS

        for attempt in range(1, max_attempts + 1):
            self.check_abort()
            self.log(
                f"{name}: automatische Kontrollmessung des oberen Reflektors "
                f"(Versuch {attempt}/{max_attempts}, max. "
                f"{float(getattr(CONFIG.tracker, 'capture_timeout_s', 10.0)):.1f} s)..."
            )

            result = self._capture_mark_measurement(point)
            result["attempt"] = attempt
            best_result = result

            d2d = float(result["d2d"])
            if d2d <= threshold_mm:
                if attempt > 1:
                    self.log(
                        f"{name}: Wiederholungsmessung plausibel: "
                        f"d2D={d2d:.3f} mm <= {threshold_mm:.3f} mm."
                    )
                break

            if attempt < max_attempts:
                self.log(
                    f"{name}: WARNUNG Kontrollmessung d2D={d2d:.3f} mm > "
                    f"{threshold_mm:.3f} mm. Messung wird einmal wiederholt."
                )
                time.sleep(0.25)
            else:
                warning_text = (
                    f"{name}: WARNUNG automatische Kontrollmessung weiterhin auffällig: "
                    f"d2D={d2d:.3f} mm > {threshold_mm:.3f} mm nach {max_attempts} Versuchen. "
                    "Messwert wurde gespeichert, sollte aber geprüft werden."
                )
                self.log(warning_text)
                self.gui_queue.put(("warning", warning_text))

        if best_result is None:
            raise RuntimeError(f"{name}: automatische Kontrollmessung lieferte kein Ergebnis.")

        final_d2d = float(best_result["d2d"])
        measurement_valid = final_d2d <= threshold_mm
        warning_text = "" if measurement_valid else (
            f"d2D={final_d2d:.3f} mm > {threshold_mm:.3f} mm nach {max_attempts} Versuchen"
        )

        self._store_mark_measurement(
            point=point,
            reflector_lt=best_result["reflector_lt"],
            marker_lt=best_result["marker_lt"],
            delta=best_result["delta"],
            d2d=best_result["d2d"],
            d3d=best_result["d3d"],
            measure_z_mm=measure_z_mm,
            z_delta_mm=0.0,
            attempts=int(best_result["attempt"]),
            threshold_mm=threshold_mm,
            valid=measurement_valid,
            warning=warning_text,
        )

        marker_lt = best_result["marker_lt"]
        delta = best_result["delta"]
        d2d = float(best_result["d2d"])
        d3d = float(best_result["d3d"])
        self.log(
            f"{name}: Kontrollmessung Marker_LT "
            f"X={marker_lt[0]:.3f}, Y={marker_lt[1]:.3f}, Z={marker_lt[2]:.3f} mm | "
            f"Messhöhe Stift-Z={measure_z_mm:.3f} mm, Z-Korrektur=0.000 mm | "
            f"dX={delta[0]:.3f}, dY={delta[1]:.3f}, dZ={delta[2]:.3f}, "
            f"d2D={d2d:.3f}, d3D={d3d:.3f} mm | "
            f"Versuche={int(best_result['attempt'])}, "
            f"Status={'OK' if measurement_valid else 'WARNUNG'}"
        )

    def _capture_mark_measurement(self, point: Any) -> dict[str, Any]:
        timeout_s = float(getattr(CONFIG.tracker, "capture_timeout_s", 10.0))
        settle_time_s = float(getattr(CONFIG.tracker, "capture_settle_time_s", 0.5))
        measurement = self.tracker_receiver.capture_stable_point(
            timeout_s=timeout_s,
            min_age_after_start_s=settle_time_s,
        )
        self.log(
            "Kontrollmessung: stabiler Trackerpunkt als Mittelwert übernommen | "
            f"Fenster={int(getattr(measurement, 'sample_count', 1))} Werte / "
            f"{float(getattr(measurement, 'window_duration_s', 0.0)):.2f} s / "
            f"max. Streuung={float(getattr(measurement, 'max_spread_mm', 0.0)):.3f} mm | "
            f"Beruhigungszeit={settle_time_s:.1f} s"
        )
        reflector_lt = (float(measurement.x), float(measurement.y), float(measurement.z))
        marker_to_reflector_lt = self._marker_to_reflector_lt_vector()
        marker_lt = tuple(
            reflector_lt[i] - marker_to_reflector_lt[i]
            for i in range(3)
        )

        target_lt = (
            float(getattr(point, "x", 0.0)),
            float(getattr(point, "y", 0.0)),
            float(getattr(point, "z", 0.0)),
        )
        delta = tuple(marker_lt[i] - target_lt[i] for i in range(3))
        d2d = math.hypot(delta[0], delta[1])
        d3d = math.sqrt(delta[0] * delta[0] + delta[1] * delta[1] + delta[2] * delta[2])

        return {
            "reflector_lt": reflector_lt,
            "marker_lt": marker_lt,
            "delta": delta,
            "d2d": d2d,
            "d3d": d3d,
        }

    def _increment_marking_count(self, point: Any) -> None:
        try:
            current = int(getattr(point, "marking_count", 0) or 0)
        except Exception:
            current = 0
        try:
            setattr(point, "marking_count", current + 1)
        except Exception:
            pass

    @staticmethod
    def _set_marking_state(point: Any, state: str, *, error: str | None = None) -> None:
        values = {
            "marking_state": state,
            "marking_state_updated_at": datetime.now().isoformat(timespec="seconds"),
            "marking_error": error,
        }
        for key, value in values.items():
            try:
                setattr(point, key, value)
            except Exception:
                pass

    def _checkpoint(self, reason: str, in_progress_point: str | None) -> None:
        if self.on_checkpoint is None:
            return
        try:
            self.on_checkpoint(reason, in_progress_point)
        except Exception as exc:
            self.log(f"WARNUNG: Autosave fehlgeschlagen: {exc}")

    def _clear_mark_measurement(self, point: Any) -> None:
        measurement_fields = (
            "measured_after_marking",
            "measurement_method",
            "measured_at",
            "measured_reflector_lt_x",
            "measured_reflector_lt_y",
            "measured_reflector_lt_z",
            "measured_marker_lt_x",
            "measured_marker_lt_y",
            "measured_marker_lt_z",
            "measurement_dx",
            "measurement_dy",
            "measurement_dz",
            "measurement_d2d",
            "measurement_d3d",
            "measurement_robot_z_mm",
            "measurement_z_correction_mm",
            "measurement_attempts",
            "measurement_retry_threshold_mm",
            "measurement_valid",
            "measurement_warning",
        )
        for field in measurement_fields:
            try:
                if field == "measured_after_marking":
                    setattr(point, field, False)
                else:
                    setattr(point, field, None)
            except Exception:
                pass

    def _store_mark_measurement(
            self,
            *,
            point: Any,
            reflector_lt: tuple[float, float, float],
            marker_lt: tuple[float, float, float],
            delta: tuple[float, float, float],
            d2d: float,
            d3d: float,
            measure_z_mm: float,
            z_delta_mm: float,
            attempts: int,
            threshold_mm: float,
            valid: bool,
            warning: str,
    ) -> None:
        values = {
            "measured_after_marking": True,
            "measurement_method": "upper_reflector_offset",
            "measured_at": datetime.now().isoformat(timespec="seconds"),
            "measured_reflector_lt_x": reflector_lt[0],
            "measured_reflector_lt_y": reflector_lt[1],
            "measured_reflector_lt_z": reflector_lt[2],
            "measured_marker_lt_x": marker_lt[0],
            "measured_marker_lt_y": marker_lt[1],
            "measured_marker_lt_z": marker_lt[2],
            "measurement_dx": delta[0],
            "measurement_dy": delta[1],
            "measurement_dz": delta[2],
            "measurement_d2d": d2d,
            "measurement_d3d": d3d,
            "measurement_robot_z_mm": measure_z_mm,
            "measurement_z_correction_mm": z_delta_mm,
            "measurement_attempts": attempts,
            "measurement_retry_threshold_mm": threshold_mm,
            "measurement_valid": valid,
            "measurement_warning": warning,
        }
        for key, value in values.items():
            try:
                setattr(point, key, value)
            except Exception:
                pass

    def _marker_to_reflector_lt_vector(self) -> tuple[float, float, float]:
        vector = getattr(self.trafo_manager, "marker_to_reflector_lt", None)
        if vector is not None:
            try:
                return (float(vector[0]), float(vector[1]), float(vector[2]))
            except Exception:
                pass

        offset_robot = tuple(float(v) for v in CONFIG.transformation.marker_to_reflector_robot)
        trafo = getattr(self.trafo_manager, "active_trafo", None)
        rotation = getattr(trafo, "rotation", None)
        if rotation is None:
            raise RuntimeError(
                "Automatische Messung ist aktiv, aber marker_to_reflector_lt/Rotation ist nicht verfügbar."
            )

        return self._apply_rotation_to_vector(rotation, offset_robot)

    @staticmethod
    def _apply_rotation_to_vector(rotation: Any, vector: tuple[float, float, float]) -> tuple[float, float, float]:
        values: list[float] = []
        for row in range(3):
            total = 0.0
            row_available = False
            for col in range(3):
                try:
                    cöff = float(rotation[row, col])
                except Exception:
                    try:
                        cöff = float(rotation[row][col])
                    except Exception:
                        if row == 2 and col == 2:
                            cöff = 1.0
                        elif row == 2 or col == 2:
                            cöff = 0.0
                        else:
                            raise RuntimeError("Rotationsmatrix für automatische Messung ist unvollständig.")
                row_available = True
                total += cöff * vector[col]
            if not row_available:
                raise RuntimeError("Rotationsmatrix für automatische Messung ist unvollständig.")
            values.append(total)
        return values[0], values[1], values[2]

    def _marker_angle_deg(self) -> float:
        base_angle = float(getattr(CONFIG.marker, "angle_deg", 0.0))

        if not bool(self.align_to_tracker_axes_var.get()):
            return self._normalize_angle_360(base_angle)

        tracker_x_angle_robot_deg = self._tracker_x_axis_angle_robot_deg()
        if tracker_x_angle_robot_deg is None:
            raise RuntimeError(
                "Markierausrichtung an LT-X-Achse ist aktiv, "
                "aber aus der Transformation konnte kein Rotationswinkel bestimmt werden."
            )

        return self._normalize_angle_360(tracker_x_angle_robot_deg + base_angle)

    def _tracker_x_axis_angle_robot_deg(self) -> float | None:
        if self.trafo_manager is None or not bool(getattr(self.trafo_manager, "valid", False)):
            return None

        trafo = getattr(self.trafo_manager, "active_trafo", None)
        rotation = getattr(trafo, "rotation", None)
        if rotation is None:
            return None

        try:
            # Annahme analog zur Haupt-App:
            # rotation bildet Roboterachsen ins Lasertracker-System ab.
            # Die LT-X-Achse im Robotersystem ergibt sich aus R^T * [1, 0].
            vx_robot = float(rotation[0, 0])
            vy_robot = float(rotation[0, 1])
        except Exception:
            try:
                vx_robot = float(rotation[0][0])
                vy_robot = float(rotation[0][1])
            except Exception:
                return None

        if abs(vx_robot) < 1e-12 and abs(vy_robot) < 1e-12:
            return None

        return math.degrees(math.atan2(vy_robot, vx_robot))

    @staticmethod
    def _normalize_angle_360(angle_deg: float) -> float:
        return float(angle_deg) % 360.0

    def get_label_for_point(self, point: Any) -> str:
        mode = self.label_mode_var.get()

        if mode == LABEL_NONE:
            return ""

        if mode == LABEL_REMARK:
            return str(getattr(point, "remark", "")).strip()

        return str(getattr(point, "name", "")).strip()

    @staticmethod
    def marker_shape_for_point(point: Any) -> str:
        del point
        return str(getattr(CONFIG.marker, "shape", "plus")).strip() or "plus"

    @staticmethod
    def marker_text_for_point(point: Any) -> str:
        del point
        return str(getattr(CONFIG.marker, "shape", "plus")).strip() or "plus"

    @staticmethod
    def remark_for_point(point: Any) -> str:
        return str(getattr(point, "remark", "")).strip()

    def _validated_marker_z_heights(self) -> tuple[float, float, float]:
        z_min = float(getattr(CONFIG.xyz, "z_min", 150.0))
        z_max = float(getattr(CONFIG.xyz, "z_max", 200.0))

        z_mark = float(getattr(CONFIG.marker, "z_mark_mm", 166.0))
        z_clear = float(getattr(CONFIG.marker, "z_clear_mm", z_mark + 5.0))
        z_travel = float(getattr(CONFIG.marker, "z_travel_mm", z_mark + 10.0))

        if not (z_min <= z_mark <= z_clear <= z_travel <= z_max):
            raise ValueError(
                "Ungültige Marker-Z-Höhen. Erwartet: "
                f"{z_min:.3f} <= Z_MARK <= Z_CLEAR <= Z_TRAVEL <= {z_max:.3f} mm. "
                f"Aktuell: Z_MARK={z_mark:.3f}, "
                f"Z_CLEAR={z_clear:.3f}, Z_TRAVEL={z_travel:.3f}."
            )

        return z_mark, z_clear, z_travel

    def _validate_runtime_state(self) -> None:
        if self.xyz_worker is None:
            raise RuntimeError("XYZ-Worker ist nicht verfügbar.")

        state = self.xyz_state_getter()
        if state is None:
            raise RuntimeError("Kein XYZ-Zustand verfügbar.")
        if not bool(getattr(state, "connected", False)):
            raise RuntimeError("XYZ ist nicht verbunden.")
        if not bool(getattr(state, "homed", False)):
            raise RuntimeError("XYZ-Homing wurde noch nicht durchgeführt.")

        if self.trafo_manager is None or not bool(getattr(self.trafo_manager, "valid", False)):
            raise RuntimeError("Keine gültige Transformation vorhanden.")

    def send_robot_command(self, command: str, timeout_s: float, **kwargs: Any) -> None:
        self.xyz_worker.send_command(command, **kwargs)
        self.wait_robot_done(timeout_s=timeout_s)

    def wait_robot_done(self, timeout_s: float) -> None:
        start = time.time()
        while time.time() - start < timeout_s:
            self.check_abort()
            state = self.xyz_state_getter()
            queue_empty = True
            try:
                queue_empty = self.xyz_worker.command_queue.empty()
            except Exception:
                queue_empty = True

            busy = bool(getattr(state, "busy", False)) if state is not None else False
            error_text = getattr(state, "error_text", "") if state is not None else ""

            if queue_empty and not busy:
                if error_text:
                    raise RuntimeError(str(error_text))
                return

            time.sleep(0.05)

        raise TimeoutError("Timeout beim Warten auf XYZRobotWorker.")

    # --------------------------------------------------
    # Queue / state
    # --------------------------------------------------

    def process_gui_queue(self) -> None:
        if self.closed:
            return

        try:
            while True:
                kind, payload = self.gui_queue.get_nowait()

                if kind == "log":
                    self._write_log(str(payload))
                elif kind == "points_changed":
                    self.refresh_after_point_change()
                elif kind == "marking_progress":
                    completed, total, status = payload
                    self._set_marking_progress(
                        completed=int(completed),
                        total=int(total),
                        status=str(status),
                    )
                elif kind == "workflow_finished":
                    self.workflow_running = False
                    self.refresh_after_point_change()
                    self.update_buttons()
                    operation_kind = payload.get("kind") if isinstance(payload, dict) else None
                    if operation_kind == "marking":
                        self.show_marking_summary(payload.get("outcomes", []))
                        if self.on_finished:
                            self.on_finished()
                    elif operation_kind == "preview":
                        action = payload.get("action")
                        if action == "planned_marking":
                            result = payload.get("result")
                            if result is not None:
                                self.start_marking([result])
                        elif action == "point_only":
                            self.show_marking_summary(payload.get("outcomes", []))
                            if self.on_finished:
                                self.on_finished()
                elif kind == "preview_ready":
                    result, release_event, decision = payload
                    try:
                        decision["action"] = self.ask_preview_action(result)
                    finally:
                        release_event.set()
                elif kind == "text_overflow":
                    request = payload
                    try:
                        request["action"] = self.ask_text_overflow_action(
                            str(request["point_name"]),
                            str(request["reason"]),
                        )
                    finally:
                        request["event"].set()
                elif kind == "warning":
                    messagebox.showwarning("Punkte markieren", str(payload), parent=self.window)
                elif kind == "error":
                    messagebox.showerror("Punkte markieren", str(payload), parent=self.window)
        except queue.Empty:
            pass

        if not self.closed:
            self.window.after(100, self.process_gui_queue)

    def show_marking_summary(self, outcomes: list[MarkingOutcome]) -> None:
        if not outcomes:
            return
        messagebox.showinfo(
            "Absteckung abgeschlossen",
            format_marking_summary(outcomes),
            parent=self.window,
            default=messagebox.OK,
        )

    def _wait_for_text_overflow_decision(self, point_name: str, reason: str) -> str:
        request = {
            "point_name": point_name,
            "reason": reason,
            "action": "skip",
            "event": threading.Event(),
        }
        self.gui_queue.put(("text_overflow", request))
        while not request["event"].wait(0.1):
            self.check_abort()
        return str(request["action"])

    def ask_text_overflow_action(self, point_name: str, reason: str) -> str:
        selected = {"value": "skip"}
        dialog = tk.Toplevel(self.window)
        dialog.title("Markierung mit Text nicht möglich")
        dialog.transient(self.window)
        dialog.resizable(False, False)
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=16)
        frame.grid(row=0, column=0, sticky="nsew")
        ttk.Label(
            frame,
            text=(
                f"{point_name}: Markierung mit Text nicht möglich. Text zu groß.\n\n"
                f"{reason}\n\nWie soll fortgefahren werden?"
            ),
            justify="left",
            wraplength=520,
        ).grid(row=0, column=0, columnspan=2, sticky="w", pady=(0, 16))

        def finish(action: str) -> None:
            selected["value"] = action
            dialog.destroy()

        ttk.Button(
            frame,
            text="Ohne Text markieren",
            command=lambda: finish("without_text"),
        ).grid(row=1, column=0, padx=(0, 6), sticky="ew")
        skip_button = ttk.Button(
            frame,
            text="Markierung überspringen",
            command=lambda: finish("skip"),
        )
        skip_button.grid(row=1, column=1, padx=(6, 0), sticky="ew")
        set_enter_default(dialog, skip_button)
        dialog.protocol("WM_DELETE_WINDOW", lambda: finish("skip"))
        dialog.bind("<Escape>", lambda _event: finish("skip"))
        dialog.update_idletasks()
        x = self.window.winfo_rootx() + max((self.window.winfo_width() - dialog.winfo_width()) // 2, 0)
        y = self.window.winfo_rooty() + max((self.window.winfo_height() - dialog.winfo_height()) // 2, 0)
        dialog.geometry(f"+{x}+{y}")
        self.window.wait_window(dialog)
        return str(selected["value"])

    def ask_preview_action(self, result: PointReachability) -> str:
        selected_action = {"value": "cancel"}
        dialog = tk.Toplevel(self.window)
        dialog.title("Absteckposition anzeigen")
        dialog.transient(self.window)
        dialog.resizable(False, False)
        dialog.grab_set()

        frame = ttk.Frame(dialog, padding=16)
        frame.grid(row=0, column=0, sticky="nsew")
        frame.grid_columnconfigure(0, weight=1)

        ttk.Label(
            frame,
            text=(
                f"{result.name}: Der Stift steht auf der Absteckposition "
                "und ist auf Z_CLEAR abgesenkt.\n\n"
                "Wie soll fortgefahren werden?"
            ),
            justify="left",
            wraplength=520,
        ).grid(row=0, column=0, columnspan=3, sticky="w", pady=(0, 16))

        def finish(action: str) -> None:
            if action == "point_only" and bool(getattr(result.point, "marked", False)):
                confirmed = messagebox.askyesno(
                    "Punkt erneut markieren",
                    f"{result.name} ist bereits markiert.\n\n"
                    "Beim erneuten Markieren als einzelner Punkt werden vorhandene "
                    "Kontrollmesswerte gelöscht.\n\nFortfahren?",
                    parent=dialog,
                )
                if not confirmed:
                    return
            selected_action["value"] = action
            dialog.destroy()

        ttk.Button(
            frame,
            text="Abbrechen",
            command=lambda: finish("cancel"),
        ).grid(row=1, column=0, padx=(0, 6), sticky="ew")
        ttk.Button(
            frame,
            text="Markierung durchführen",
            command=lambda: finish("planned_marking"),
        ).grid(row=1, column=1, padx=6, sticky="ew")
        ttk.Button(
            frame,
            text="Nur Punkt markieren",
            command=lambda: finish("point_only"),
        ).grid(row=1, column=2, padx=(6, 0), sticky="ew")

        dialog.protocol("WM_DELETE_WINDOW", lambda: finish("cancel"))
        dialog.bind("<Escape>", lambda _event: finish("cancel"))
        dialog.update_idletasks()
        x = self.window.winfo_rootx() + max(
            (self.window.winfo_width() - dialog.winfo_width()) // 2,
            0,
        )
        y = self.window.winfo_rooty() + max(
            (self.window.winfo_height() - dialog.winfo_height()) // 2,
            0,
        )
        dialog.geometry(f"+{x}+{y}")
        self.window.wait_window(dialog)
        return str(selected_action["value"])

    def refresh_after_point_change(self) -> None:
        all_results = evaluate_points_reachability(
            points=self.points,
            trafo_manager=self.trafo_manager,
            config=CONFIG,
            log=self.log,
            debug=True,
        )
        apply_reachability_to_points(all_results)
        self.reachable_results = reachable_points_only(all_results)

        # Bestehende Auswahl möglichst erhalten.
        previously_selected_names = {
            self.result_by_iid[iid].name
            for iid in self.selected_iids
            if iid in self.result_by_iid
        }

        self.result_by_iid.clear()
        self.selected_iids.clear()
        for item in self.tree.get_children():
            self.tree.delete(item)

        for index, result in enumerate(self.reachable_results):
            iid = str(index)
            self.result_by_iid[iid] = result
            is_selected = result.name in previously_selected_names and self._result_can_be_marked(result)
            if is_selected:
                self.selected_iids.add(iid)
            self.tree.insert(
                "",
                "end",
                iid=iid,
                values=(
                    SELECTED if is_selected else NOT_SELECTED,
                    result.name,
                    result.status_text,
                    measurement_status_text(result.point),
                    self.marker_text_for_point(result.point),
                    self.remark_for_point(result.point),
                ),
            )

        if self.on_points_changed:
            self.on_points_changed()

    def _set_marking_progress(self, *, completed: int, total: int, status: str) -> None:
        """Aktualisiert den sichtbaren Fortschritt der aktuellen Absteckung."""
        safe_total = max(int(total), 0)
        safe_completed = min(max(int(completed), 0), safe_total)
        self.marking_status_var.set(status)
        self.marking_progressbar.configure(maximum=max(safe_total, 1))
        self.marking_progress_var.set(float(safe_completed))
        self.marking_progress_text_var.set(
            f"{safe_completed}/{safe_total} Punkte abgesteckt"
        )

    def log(self, text: str) -> None:
        self.gui_queue.put(("log", text))
        if self.external_log:
            self.external_log(f"[Punkte markieren] {text}")

    def _write_log(self, text: str) -> None:
        timestamp = time.strftime("%H:%M:%S")
        try:
            self.textbox.insert("end", f"[{timestamp}] {text}\n")
            self.textbox.see("end")
        except Exception:
            pass

    def check_abort(self) -> None:
        if self.abort_event.is_set():
            raise InterruptedError()

    def close(self) -> None:
        if self.workflow_running:
            self.abort_event.set()
            self.log("Abbruch angefordert...")
            return

        if self.closed:
            return

        self.move_robot_to_z_travel_on_close()

        self.closed = True
        try:
            self.window.grab_release()
        except Exception:
            pass
        self.window.destroy()

    def move_robot_to_z_travel_on_close(self) -> None:
        """Fährt beim Schließen des Markierdialogs defensiv auf Z_TRAVEL.

        Der Befehl wird asynchron in die XYZ-Worker-Queue gelegt. Dadurch bleibt
        das Schließen des Dialogs reaktionsschnell und der Roboter fährt nach
        Abschluss eventuell bereits gepufferter Befehle auf sichere Fahrhöhe.
        """

        try:
            state = self.xyz_state_getter()
            if self.xyz_worker is None or state is None:
                return
            if not bool(getattr(state, "connected", False)):
                return
            if not bool(getattr(state, "homed", False)):
                return

            z_travel = float(getattr(CONFIG.marker, "z_travel_mm", 176.0))
            self.xyz_worker.send_command(
                "move_absolute",
                z=z_travel,
                feedrate=900.0,
            )
            self.log(f"Dialog geschlossen: fahre Z_TRAVEL={z_travel:.3f} mm an.")
        except Exception as exc:
            self.log(f"Z_TRAVEL beim Schließen konnte nicht angefordert werden: {exc}")


def _center_window(parent: tk.Misc, window: tk.Toplevel, width: int, height: int) -> None:
    parent.update_idletasks()

    try:
        parent_x = parent.winfo_rootx()
        parent_y = parent.winfo_rooty()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()
    except Exception:
        parent_x = 0
        parent_y = 0
        parent_w = width
        parent_h = height

    x = parent_x + max((parent_w - width) // 2, 0)
    y = parent_y + max((parent_h - height) // 2, 0)
    window.geometry(f"{width}x{height}+{x}+{y}")

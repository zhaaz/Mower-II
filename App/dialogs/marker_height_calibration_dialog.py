"""Bearbeitet und speichert die drei sicherheitsrelevanten Marker-Z-Höhen."""

# App/dialogs/marker_height_calibration_dialog.py

from __future__ import annotations

import time
import tkinter as tk
from tkinter import messagebox, ttk
from typing import Any, Callable

from config.mower_config import CONFIG, update_marker_z_heights_mm
from App.dialogs.dialog_keyboard import set_enter_default


StateGetter = Callable[[], Any]
SendCommand = Callable[..., bool]
ReadPositionFunction = Callable[[], None]
LogFunction = Callable[[str], None]
ActionFunction = Callable[[str], None]
FinishedCallback = Callable[[], None]


FONT_NORMAL = ("Segoe UI", 10)
FONT_BOLD = ("Segoe UI", 10, "bold")
FONT_SECTION = ("Segoe UI", 11, "bold")
FONT_MONO = ("Consolas", 10)


def show_marker_height_calibration_dialog(
        *,
        parent: tk.Misc,
        config: Any,
        xyz_state_getter: StateGetter,
        send_xyz_command: SendCommand,
        read_xyz_position: ReadPositionFunction,
        log: LogFunction | None = None,
        set_current_action: ActionFunction | None = None,
        on_finished: FinishedCallback | None = None,
) -> None:
    """Dialog zur Kalibrierung der Markerhöhen Z_MARK/Z_CLEAR/Z_TRAVEL."""

    dialog = MarkerHeightCalibrationDialog(
        parent=parent,
        config=config,
        xyz_state_getter=xyz_state_getter,
        send_xyz_command=send_xyz_command,
        read_xyz_position=read_xyz_position,
        log=log,
        set_current_action=set_current_action,
        on_finished=on_finished,
    )
    dialog.show()


class MarkerHeightCalibrationDialog:
    def __init__(
            self,
            *,
            parent: tk.Misc,
            config: Any,
            xyz_state_getter: StateGetter,
            send_xyz_command: SendCommand,
            read_xyz_position: ReadPositionFunction,
            log: LogFunction | None = None,
            set_current_action: ActionFunction | None = None,
            on_finished: FinishedCallback | None = None,
    ) -> None:
        self.parent = parent
        self.config = config
        self.xyz_state_getter = xyz_state_getter
        self.send_xyz_command = send_xyz_command
        self.read_xyz_position = read_xyz_position
        self.external_log = log
        self.set_current_action = set_current_action
        self.on_finished = on_finished

        self.saved = False
        self.current_z_mark = float(getattr(config.marker, "z_mark_mm", 166.0))
        self.current_z_clear = float(getattr(config.marker, "z_clear_mm", self.current_z_mark + 5.0))
        self.current_z_travel = float(getattr(config.marker, "z_travel_mm", self.current_z_mark + 10.0))
        self.proposed_z_mark: float | None = self.current_z_mark

        # Beim Abbrechen wird auf die bisher konfigurierte Fahrhoehe gefahren;
        # nach dem Speichern auf den neuen Z_TRAVEL-Wert.
        self.safe_z_mm = self.current_z_travel

        self.window = tk.Toplevel(parent)
        self.window.title("Markerhöhe kalibrieren")
        self.window.resizable(False, False)
        self.window.transient(parent)
        self.window.grab_set()

        _center_window(parent, self.window, 700, 520)

        self._configure_styles()
        self._build_ui()
        self.window.protocol("WM_DELETE_WINDOW", self.close)
        self.window.bind("<Escape>", lambda _event: self.close())

    def show(self) -> None:
        self.log("Markerhöhen-Kalibrierung geöffnet.")
        self.refresh_position()
        self.update_display()
        self.window.after(300, self.update_position_loop)
        self.parent.wait_window(self.window)

    # --------------------------------------------------
    # UI
    # --------------------------------------------------

    def _configure_styles(self) -> None:
        style = ttk.Style(self.window)
        style.configure("MarkerHeight.TLabel", font=FONT_NORMAL)
        style.configure("MarkerHeightBold.TLabel", font=FONT_BOLD)
        style.configure("MarkerHeight.TButton", font=FONT_NORMAL, padding=(8, 4))
        style.configure("MarkerHeight.TLabelframe.Label", font=FONT_SECTION)

    def _build_ui(self) -> None:
        root = ttk.Frame(self.window, padding=12)
        root.grid(row=0, column=0, sticky="nsew")
        root.grid_columnconfigure(0, weight=1)

        value_frame = ttk.LabelFrame(root, text="Markerhöhen", padding=10, style="MarkerHeight.TLabelframe")
        value_frame.grid(row=0, column=0, sticky="ew", pady=(0, 10))
        value_frame.grid_columnconfigure(0, weight=1)
        for column in (1, 2, 3):
            value_frame.grid_columnconfigure(column, weight=0, minsize=135)

        self.mark_var = tk.StringVar(value=f"{self.current_z_mark:.3f}")
        self.clear_var = tk.StringVar(value=f"{self.current_z_clear:.3f}")
        self.travel_var = tk.StringVar(value=f"{self.current_z_travel:.3f}")
        self.mark_diff_var = tk.StringVar()
        self.clear_diff_var = tk.StringVar()
        self.travel_diff_var = tk.StringVar()

        for column, text in enumerate(("Wert", "Aktuell [mm]", "Neu [mm]", "Differenz [mm]")):
            ttk.Label(value_frame, text=text, style="MarkerHeightBold.TLabel").grid(
                row=0, column=column, padx=6, pady=(0, 7), sticky="w"
            )

        rows = (
            ("Z_MARK", self.current_z_mark, self.mark_var, self.mark_diff_var),
            ("Z_CLEAR", self.current_z_clear, self.clear_var, self.clear_diff_var),
            ("Z_TRAVEL", self.current_z_travel, self.travel_var, self.travel_diff_var),
        )
        for row, (name, current, new_var, diff_var) in enumerate(rows, start=1):
            ttk.Label(value_frame, text=name, style="MarkerHeight.TLabel").grid(row=row, column=0, padx=6, pady=4, sticky="w")
            ttk.Label(value_frame, text=f"{current:.3f}", font=FONT_MONO).grid(row=row, column=1, padx=6, pady=4, sticky="w")
            ttk.Entry(value_frame, textvariable=new_var, width=14, font=FONT_MONO).grid(row=row, column=2, padx=6, pady=4, sticky="w")
            ttk.Label(value_frame, textvariable=diff_var, font=FONT_MONO).grid(row=row, column=3, padx=6, pady=4, sticky="w")
            new_var.trace_add("write", lambda *_args: self.update_differences())

        control_frame = ttk.LabelFrame(root, text="Z-Achse verfahren", padding=10, style="MarkerHeight.TLabelframe")
        control_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
        for col in range(3):
            control_frame.grid_columnconfigure(col, weight=1)

        self.step_z_var = tk.StringVar(value="0.1")
        self.pos_var = tk.StringVar(value="Aktuelle Z: ---.--- mm")

        ttk.Label(control_frame, text="Schritt Z [mm]:", style="MarkerHeight.TLabel").grid(row=0, column=0, padx=(0, 8), pady=3, sticky="w")
        ttk.Entry(control_frame, textvariable=self.step_z_var, width=12).grid(row=0, column=1, padx=(0, 16), pady=3, sticky="w")
        ttk.Label(control_frame, textvariable=self.pos_var, font=FONT_MONO).grid(row=0, column=2, pady=3, sticky="e")

        ttk.Button(control_frame, text="Z+", command=lambda: self.jog_z(1.0), style="MarkerHeight.TButton").grid(row=1, column=0, padx=(0, 6), pady=(8, 0), sticky="ew")
        ttk.Button(control_frame, text="Z-", command=lambda: self.jog_z(-1.0), style="MarkerHeight.TButton").grid(row=1, column=1, padx=6, pady=(8, 0), sticky="ew")
        ttk.Button(control_frame, text="Aktuelle Z als Z_MARK", command=self.take_current_z_as_mark, style="MarkerHeight.TButton").grid(row=1, column=2, padx=(6, 0), pady=(8, 0), sticky="ew")

        info_frame = ttk.LabelFrame(root, text="Hinweis", padding=10, style="MarkerHeight.TLabelframe")
        info_frame.grid(row=2, column=0, sticky="ew", pady=(0, 10))
        ttk.Label(
            info_frame,
            text=(
                "Die neuen Markerhöhen können direkt eingegeben werden. Für Z_MARK kann die Z-Achse "
                "vorsichtig verfahren und die aktuelle Position übernommen werden; anschließend fährt der "
                "Stift automatisch auf den neuen Z_TRAVEL-Wert. Es muss Z_MARK ≤ Z_CLEAR ≤ Z_TRAVEL gelten."
            ),
            wraplength=620,
            justify="left",
            style="MarkerHeight.TLabel",
        ).grid(row=0, column=0, sticky="ew")

        button_frame = ttk.Frame(root)
        button_frame.grid(row=3, column=0, sticky="ew")
        for col in range(2):
            button_frame.grid_columnconfigure(col, weight=1)

        self.btn_cancel = ttk.Button(button_frame, text="Abbrechen", command=self.close, style="MarkerHeight.TButton")
        self.btn_cancel.grid(row=0, column=0, padx=(0, 6), sticky="ew")
        ttk.Button(button_frame, text="Neue Werte speichern", command=self.save_z_mark, style="MarkerHeight.TButton").grid(row=0, column=1, padx=(6, 0), sticky="ew")

        self.update_differences()
        set_enter_default(self.window, self.btn_cancel)

    # --------------------------------------------------
    # Actions
    # --------------------------------------------------

    def refresh_position(self) -> None:
        try:
            self.read_xyz_position()
        except Exception as exc:
            self.log(f"Position lesen konnte nicht angefordert werden: {exc}")

        self.update_display()

    def update_position_loop(self) -> None:
        if not self.window.winfo_exists():
            return
        self.update_display()
        self.window.after(300, self.update_position_loop)

    def jog_z(self, sign: float) -> None:
        step = self._parse_float(self.step_z_var.get(), "Schritt Z")
        if step is None:
            return

        feed = float(getattr(CONFIG.xyz, "feedrate_z", 900.0))
        dz = sign * step
        self.log(f"Markerhöhe: Jog Z dZ={dz:.3f} mm, Feedrate={feed:.0f}")
        if self.set_current_action:
            self.set_current_action("Markerhöhen-Kalibrierung: Z-Fahrt gesendet.")
        self.send_xyz_command("jog", dz=dz, feedrate=feed)

    def take_current_z_as_mark(self) -> None:
        z = self._current_z()
        if z is None:
            messagebox.showwarning("Markerhöhe", "Keine aktuelle Z-Position vorhanden.", parent=self.window)
            return

        self.proposed_z_mark = float(z)
        self.mark_var.set(f"{self.proposed_z_mark:.3f}")
        self.log(f"Neues Z_MARK vorgemerkt: {self.proposed_z_mark:.3f} mm")
        self.update_display()

        z_travel = self._parse_float(self.travel_var.get(), "Z_TRAVEL")
        if z_travel is None:
            return
        try:
            z_min = float(CONFIG.xyz.z_min)
            z_max = float(CONFIG.xyz.z_max)
        except Exception as exc:
            messagebox.showerror("Markerhöhe", str(exc), parent=self.window)
            return
        if not z_min <= z_travel <= z_max:
            messagebox.showerror(
                "Markerhöhe",
                f"Z_TRAVEL={z_travel:.3f} mm liegt außerhalb des "
                f"Arbeitsbereichs [{z_min:.3f}, {z_max:.3f}] mm.",
                parent=self.window,
            )
            return

        feedrate = float(getattr(CONFIG.xyz, "feedrate_z", 900.0))
        self.log(
            f"Z_MARK gesetzt: fahre den Stift auf Z_TRAVEL={z_travel:.3f} mm."
        )
        if self.set_current_action:
            self.set_current_action(
                f"Markerhöhen-Kalibrierung: fahre auf Z_TRAVEL={z_travel:.3f} mm."
            )
        self.send_xyz_command(
            "move_absolute",
            z=z_travel,
            feedrate=feedrate,
        )

    def save_z_mark(self) -> None:
        z_mark = self._parse_float(self.mark_var.get(), "Z_MARK")
        z_clear = self._parse_float(self.clear_var.get(), "Z_CLEAR")
        z_travel = self._parse_float(self.travel_var.get(), "Z_TRAVEL")
        if z_mark is None or z_clear is None or z_travel is None:
            return

        if not self._validate_heights_in_workspace(
            z_mark=z_mark,
            z_clear=z_clear,
            z_travel=z_travel,
            show_success=True,
        ):
            return

        if not (z_mark <= z_clear <= z_travel):
            messagebox.showerror(
                "Markerhöhe",
                "Die Höhen müssen Z_MARK <= Z_CLEAR <= Z_TRAVEL erfüllen.",
                parent=self.window,
            )
            return

        confirmed = messagebox.askyesno(
            "Markerhöhen speichern",
            "Folgende Markerhöhen liegen innerhalb des Z-Arbeitsbereichs und werden gespeichert:\n\n"
            f"Z_MARK   = {z_mark:.3f} mm\n"
            f"Z_CLEAR  = {z_clear:.3f} mm\n"
            f"Z_TRAVEL = {z_travel:.3f} mm\n\n"
            f"Anschließend wird auf Z_TRAVEL={z_travel:.3f} mm gefahren und das Fenster geschlossen.\n\n"
            "Fortfahren?",
            parent=self.window,
        )
        if not confirmed:
            self.log("Speichern der Markerhöhen vom Nutzer abgebrochen.")
            return

        try:
            update_marker_z_heights_mm(
                z_mark_mm=z_mark,
                z_clear_mm=z_clear,
                z_travel_mm=z_travel,
            )
            CONFIG.marker.z_mark_mm = z_mark
            CONFIG.marker.z_clear_mm = z_clear
            CONFIG.marker.z_travel_mm = z_travel
        except Exception as exc:
            self.log(f"FEHLER beim Speichern der Markerhöhen: {exc}")
            messagebox.showerror("Markerhöhe", str(exc), parent=self.window)
            return

        self.current_z_mark = z_mark
        self.current_z_clear = z_clear
        self.current_z_travel = z_travel
        self.safe_z_mm = z_travel
        self.saved = True
        self.log(
            f"Markerhöhen gespeichert: Z_MARK={z_mark:.3f} mm | "
            f"Z_CLEAR={z_clear:.3f} mm | "
            f"Z_TRAVEL={z_travel:.3f} mm"
        )
        if self.set_current_action:
            self.set_current_action("Markerhöhen gespeichert. Fahre auf sichere Höhe.")
        if self.on_finished:
            self.on_finished()
        self._move_to_safe_height(reason="nach dem Speichern")
        try:
            self.window.grab_release()
        except Exception:
            pass
        self.window.destroy()

    def close(self) -> None:
        self._move_to_safe_height(reason="beim Schließen")
        try:
            self.window.grab_release()
        except Exception:
            pass
        self.window.destroy()

    # --------------------------------------------------
    # Display / helpers
    # --------------------------------------------------

    def _workspace_text(self) -> str:
        try:
            z_min = float(CONFIG.xyz.z_min)
            z_max = float(CONFIG.xyz.z_max)
            return f"Z_MIN={z_min:.3f} mm   Z_MAX={z_max:.3f} mm"
        except Exception:
            return "Z_MIN=---.--- mm   Z_MAX=---.--- mm"

    def _validate_heights_in_workspace(
            self,
            *,
            z_mark: float,
            z_clear: float,
            z_travel: float,
            show_success: bool = False,
    ) -> bool:
        try:
            z_min = float(CONFIG.xyz.z_min)
            z_max = float(CONFIG.xyz.z_max)
        except Exception as exc:
            messagebox.showerror(
                "Markerhöhe",
                f"Z-Arbeitsbereich konnte nicht gelesen werden: {exc}",
                parent=self.window,
            )
            return False

        values = (("Z_MARK", z_mark), ("Z_CLEAR", z_clear), ("Z_TRAVEL", z_travel))
        outside = [
            (name, float(value))
            for name, value in values
            if not (z_min <= float(value) <= z_max)
        ]

        safe_z = float(getattr(self, "safe_z_mm", 180.0))
        safe_inside = z_min <= safe_z <= z_max

        if outside or not safe_inside:
            lines = [
                f"Z-Arbeitsbereich: [{z_min:.3f}, {z_max:.3f}] mm",
                "",
            ]
            if outside:
                lines.append("Folgende Markerhöhen liegen außerhalb:")
                for name, value in outside:
                    lines.append(f"  {name} = {value:.3f} mm")
                lines.append("")
            if not safe_inside:
                lines.append(f"Sichere Höhe Z={safe_z:.3f} mm liegt außerhalb des Arbeitsbereichs.")
            messagebox.showerror(
                "Markerhöhe",
                "\n".join(lines),
                parent=self.window,
            )
            return False

        if show_success:
            self.log(
                f"Sicherheitsprüfung OK: Z-Arbeitsbereich [{z_min:.3f}, {z_max:.3f}] mm, "
                f"Z_MARK={z_mark:.3f}, Z_CLEAR={z_clear:.3f}, Z_TRAVEL={z_travel:.3f}, "
                f"sichere Höhe={safe_z:.3f}."
            )
        return True

    def _move_to_safe_height(self, *, reason: str) -> bool:
        safe_z = float(getattr(self, "safe_z_mm", 180.0))
        try:
            z_min = float(CONFIG.xyz.z_min)
            z_max = float(CONFIG.xyz.z_max)
        except Exception as exc:
            self.log(f"Sichere Z-Fahrt {reason} nicht möglich: Arbeitsbereich unbekannt: {exc}")
            return False

        if not (z_min <= safe_z <= z_max):
            messagebox.showerror(
                "Markerhöhe",
                f"Sichere Höhe Z={safe_z:.3f} mm liegt außerhalb des Arbeitsbereichs "
                f"[{z_min:.3f}, {z_max:.3f}] mm.\n\n"
                "Die automatische Sicherheitsfahrt wird nicht gesendet.",
                parent=self.window,
            )
            self.log(
                f"Sichere Z-Fahrt {reason} nicht gesendet: "
                f"Z={safe_z:.3f} außerhalb [{z_min:.3f}, {z_max:.3f}]."
            )
            return False

        feedrate = float(getattr(CONFIG.xyz, "feedrate_z", 900.0))
        self.log(f"Fahre {reason} auf sichere Höhe: Z={safe_z:.3f} mm, Feedrate={feedrate:.0f}.")
        if self.set_current_action:
            self.set_current_action(f"Markerhöhen-Kalibrierung: fahre auf sichere Höhe Z={safe_z:.3f} mm.")

        try:
            return bool(self.send_xyz_command("move_absolute", z=safe_z, feedrate=feedrate))
        except Exception as exc:
            self.log(f"Sichere Z-Fahrt {reason} konnte nicht gesendet werden: {exc}")
            messagebox.showerror("Markerhöhe", str(exc), parent=self.window)
            return False

    def update_display(self) -> None:
        _, _, z = self._current_xyz()
        if z is None:
            self.pos_var.set("Aktuelle Z: ---.--- mm")
        else:
            self.pos_var.set(f"Aktuelle Z: {float(z):.3f} mm")

    def update_differences(self) -> None:
        values = (
            (self.mark_var, self.mark_diff_var, self.current_z_mark),
            (self.clear_var, self.clear_diff_var, self.current_z_clear),
            (self.travel_var, self.travel_diff_var, self.current_z_travel),
        )
        for value_var, difference_var, current in values:
            try:
                new_value = float(value_var.get().replace(",", "."))
            except ValueError:
                difference_var.set("–")
                continue
            difference_var.set(f"{new_value - current:+.3f}")

    def _current_xyz(self) -> tuple[float | None, float | None, float | None]:
        state = self.xyz_state_getter()
        if state is None:
            return None, None, None
        return (
            getattr(state, "x", None),
            getattr(state, "y", None),
            getattr(state, "z", None),
        )

    def _current_z(self) -> float | None:
        _, _, z = self._current_xyz()
        return None if z is None else float(z)

    def _parse_float(self, value: str, name: str) -> float | None:
        try:
            return float(value.replace(",", "."))
        except ValueError:
            messagebox.showerror("Markerhöhe", f"Ungültiger Wert für {name}.", parent=self.window)
            return None

    def log(self, text: str) -> None:
        if self.external_log:
            self.external_log(f"[Markerhöhe] {text}")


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

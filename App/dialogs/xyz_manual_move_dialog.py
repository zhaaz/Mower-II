"""Stellt Verbindung, Einzelachsen-Homing und manuelle XYZ-Fahrten bereit."""

# App/dialogs/xyz_manual_move_dialog.py

from __future__ import annotations

from typing import Any, Callable
import tkinter as tk
from tkinter import messagebox, ttk

from App.dialogs.dialog_keyboard import set_enter_default


StateGetter = Callable[[], Any]
SendCommand = Callable[..., bool]
ConnectFunction = Callable[[tk.Misc], None]
DisconnectFunction = Callable[[], None]
LogFunction = Callable[[str], None]
ActionFunction = Callable[[str], None]
ReadPositionFunction = Callable[[], None]


def show_xyz_manual_move_dialog(
        parent: tk.Misc,
        *,
        config: Any,
        xyz_state_getter: StateGetter,
        send_xyz_command: SendCommand,
        connect_xyz: ConnectFunction,
        disconnect_xyz: DisconnectFunction,
        read_xyz_position: ReadPositionFunction,
        log: LogFunction,
        set_current_action: ActionFunction,
) -> None:
    """Zentrale Bedienung für Verbindung, Homing und manuelle XYZ-Fahrten."""

    dialog = tk.Toplevel(parent)
    dialog.title("XYZ bedienen")
    dialog.resizable(False, False)
    dialog.transient(parent)
    dialog.grab_set()

    _center_window(parent, dialog, 700, 750)

    root = ttk.Frame(dialog, padding=12)
    root.grid(row=0, column=0, sticky="nsew")
    root.grid_columnconfigure(0, weight=1)

    ttk.Label(root, text="XYZ bedienen", font=("Segoe UI", 12, "bold")).grid(
        row=0, column=0, sticky="w", pady=(0, 10)
    )

    connection_frame = ttk.LabelFrame(root, text="Verbindung und Homing", padding=10)
    connection_frame.grid(row=1, column=0, sticky="ew", pady=(0, 10))
    connection_frame.grid_columnconfigure(0, weight=1)

    connection_var = tk.StringVar(value="Verbindung: nicht verbunden")
    ttk.Label(connection_frame, textvariable=connection_var).grid(
        row=0, column=0, columnspan=5, sticky="w"
    )
    axis_status_frame = ttk.Frame(connection_frame)
    axis_status_frame.grid(row=1, column=0, columnspan=5, sticky="w", pady=(2, 8))
    ttk.Label(axis_status_frame, text="Referenziert:").pack(side=tk.LEFT, padx=(0, 8))
    axis_indicators: dict[str, ttk.Label] = {}
    for axis in ("X", "Y", "Z"):
        indicator = ttk.Label(
            axis_status_frame,
            text="●",
            foreground="#c62828",
            font=("Segoe UI", 14, "bold"),
        )
        indicator.pack(side=tk.LEFT, padx=(8, 3))
        ttk.Label(axis_status_frame, text=axis).pack(side=tk.LEFT)
        axis_indicators[axis] = indicator

    connect_button = ttk.Button(
        connection_frame,
        text="Verbinden...",
        command=lambda: connect_xyz(dialog),
    )
    connect_button.grid(row=2, column=0, padx=(0, 6), sticky="ew")
    disconnect_button = ttk.Button(
        connection_frame,
        text="Trennen",
        command=disconnect_xyz,
    )
    disconnect_button.grid(row=2, column=1, padx=6, sticky="ew")

    def start_homing(axis: str | None) -> None:
        label = "alle Achsen" if axis is None else f"Achse {axis}"
        if axis is None:
            ok = send_xyz_command("home_all")
            action = "XYZ-Homing läuft..."
        else:
            ok = send_xyz_command("home_axis", axis=axis)
            action = f"Homing {axis} läuft..."
        if ok:
            log(f"XYZ Homing angefordert: {label}")
            set_current_action(action)

    home_all_button = ttk.Button(
        connection_frame,
        text="Alle Achsen homen",
        command=lambda: start_homing(None),
    )
    home_all_button.grid(row=3, column=0, padx=(0, 6), pady=(8, 0), sticky="ew")
    home_x_button = ttk.Button(
        connection_frame, text="X homen", command=lambda: start_homing("X")
    )
    home_x_button.grid(row=3, column=1, padx=6, pady=(8, 0), sticky="ew")
    home_y_button = ttk.Button(
        connection_frame, text="Y homen", command=lambda: start_homing("Y")
    )
    home_y_button.grid(row=3, column=2, padx=6, pady=(8, 0), sticky="ew")
    home_z_button = ttk.Button(
        connection_frame, text="Z homen", command=lambda: start_homing("Z")
    )
    home_z_button.grid(row=3, column=3, padx=6, pady=(8, 0), sticky="ew")
    for column in range(5):
        connection_frame.grid_columnconfigure(column, weight=1)

    pos_frame = ttk.LabelFrame(root, text="Aktuelle Position", padding=10)
    pos_frame.grid(row=2, column=0, sticky="ew", pady=(0, 10))
    pos_frame.grid_columnconfigure(0, weight=1)

    pos_var = tk.StringVar(value=_format_xyz_state(xyz_state_getter))
    ttk.Label(pos_frame, textvariable=pos_var, font=("Consolas", 11)).grid(
        row=0, column=0, sticky="w"
    )
    read_position_button = ttk.Button(
        pos_frame,
        text="Position aktualisieren",
        command=read_xyz_position,
    )
    read_position_button.grid(row=0, column=1, padx=(12, 0), sticky="e")

    parameter_frame = ttk.LabelFrame(root, text="Parameter", padding=10)
    parameter_frame.grid(row=3, column=0, sticky="ew", pady=(0, 10))
    for col in (1, 3):
        parameter_frame.grid_columnconfigure(col, weight=1)

    default_feed_xy = _config_float(config, "xyz", "default_feedrate", 3000.0)
    default_feed_z = _config_float(config, "xyz", "feedrate_z", 900.0)
    workspace_center_x = (
        _config_float(config, "xyz", "x_min", 0.0)
        + _config_float(config, "xyz", "x_max", 500.0)
    ) / 2.0
    workspace_center_y = (
        _config_float(config, "xyz", "y_min", 0.0)
        + _config_float(config, "xyz", "y_max", 400.0)
    ) / 2.0
    step_xy_var = tk.StringVar(value="10.0")
    step_z_var = tk.StringVar(value="1.0")
    feed_xy_var = tk.StringVar(value=f"{default_feed_xy:.0f}")
    feed_z_var = tk.StringVar(value=f"{default_feed_z:.0f}")

    ttk.Label(parameter_frame, text="Schritt XY [mm]:").grid(row=0, column=0, padx=(0, 8), pady=3, sticky="w")
    ttk.Entry(parameter_frame, textvariable=step_xy_var, width=14).grid(row=0, column=1, padx=(0, 20), pady=3, sticky="ew")
    ttk.Label(parameter_frame, text="Feedrate XY [mm/min]:").grid(row=0, column=2, padx=(0, 8), pady=3, sticky="w")
    ttk.Entry(parameter_frame, textvariable=feed_xy_var, width=14).grid(row=0, column=3, pady=3, sticky="ew")
    ttk.Label(parameter_frame, text="Schritt Z [mm]:").grid(row=1, column=0, padx=(0, 8), pady=3, sticky="w")
    ttk.Entry(parameter_frame, textvariable=step_z_var, width=14).grid(row=1, column=1, padx=(0, 20), pady=3, sticky="ew")
    ttk.Label(parameter_frame, text="Feedrate Z [mm/min]:").grid(row=1, column=2, padx=(0, 8), pady=3, sticky="w")
    ttk.Entry(parameter_frame, textvariable=feed_z_var, width=14).grid(row=1, column=3, pady=3, sticky="ew")

    def parse_float(value: str, name: str) -> float | None:
        try:
            return float(value.replace(",", "."))
        except ValueError:
            messagebox.showerror("XYZ bedienen", f"Ungültiger Wert für {name}.", parent=dialog)
            return None

    def jog_xy(dx_sign: float, dy_sign: float) -> None:
        step = parse_float(step_xy_var.get(), "Schritt XY")
        feed = parse_float(feed_xy_var.get(), "Feedrate XY")
        if step is None or feed is None:
            return
        dx = dx_sign * step if dx_sign else 0.0
        dy = dy_sign * step if dy_sign else 0.0
        log(f"XYZ jog XY: dX={dx:.3f}, dY={dy:.3f}, Feedrate={feed:.0f}")
        send_xyz_command("jog", dx=dx, dy=dy, feedrate=feed)
        set_current_action("XYZ-Jog XY gesendet.")

    def jog_z(dz_sign: float) -> None:
        step = parse_float(step_z_var.get(), "Schritt Z")
        feed = parse_float(feed_z_var.get(), "Feedrate Z")
        if step is None or feed is None:
            return
        dz = dz_sign * step
        log(f"XYZ jog Z: dZ={dz:.3f}, Feedrate={feed:.0f}")
        send_xyz_command("jog", dz=dz, feedrate=feed)
        set_current_action("XYZ-Jog Z gesendet.")

    def move_xy_to_center() -> None:
        feed = parse_float(feed_xy_var.get(), "Feedrate XY")
        if feed is None:
            return
        log(
            "XYZ fahre auf Arbeitsraummitte: "
            f"X={workspace_center_x:.3f}, Y={workspace_center_y:.3f}, Feedrate={feed:.0f}"
        )
        send_xyz_command(
            "move_absolute",
            x=workspace_center_x,
            y=workspace_center_y,
            feedrate=feed,
        )
        set_current_action("XYZ fährt auf die Mitte des Arbeitsraums.")

    move_frame = ttk.LabelFrame(root, text="Relative Bewegung", padding=10)
    move_frame.grid(row=4, column=0, sticky="ew", pady=(0, 10))
    for col in range(5):
        move_frame.grid_columnconfigure(col, weight=1)

    move_buttons = [
        ttk.Button(move_frame, text="X+", command=lambda: jog_xy(1.0, 0.0)),
        ttk.Button(move_frame, text="Y+", command=lambda: jog_xy(0.0, 1.0)),
        ttk.Button(move_frame, text="Y-", command=lambda: jog_xy(0.0, -1.0)),
        ttk.Button(move_frame, text="X-", command=lambda: jog_xy(-1.0, 0.0)),
        ttk.Button(move_frame, text="Z+", command=lambda: jog_z(1.0)),
        ttk.Button(move_frame, text="Z-", command=lambda: jog_z(-1.0)),
    ]
    move_buttons[0].grid(row=0, column=1, padx=6, pady=4, sticky="ew")
    move_buttons[1].grid(row=1, column=0, padx=6, pady=4, sticky="ew")
    move_buttons[2].grid(row=1, column=2, padx=6, pady=4, sticky="ew")
    move_buttons[3].grid(row=2, column=1, padx=6, pady=4, sticky="ew")
    center_button = ttk.Button(move_frame, text="Auf Mitte", command=move_xy_to_center)
    center_button.grid(row=1, column=1, padx=6, pady=4, sticky="ew")
    ttk.Separator(move_frame, orient="vertical").grid(row=0, column=3, rowspan=3, padx=16, sticky="ns")
    ttk.Label(move_frame, text="Z-Achse").grid(row=0, column=4, padx=6, pady=4, sticky="w")
    move_buttons[4].grid(row=1, column=4, padx=6, pady=4, sticky="ew")
    move_buttons[5].grid(row=2, column=4, padx=6, pady=4, sticky="ew")

    abs_frame = ttk.LabelFrame(root, text="Absolute Zielposition", padding=10)
    abs_frame.grid(row=5, column=0, sticky="ew", pady=(0, 10))
    for col in (1, 3, 5):
        abs_frame.grid_columnconfigure(col, weight=1)
    x_var = tk.StringVar(value="0.000")
    y_var = tk.StringVar(value="0.000")
    z_var = tk.StringVar(value="200.000")
    ttk.Label(abs_frame, text="X:").grid(row=0, column=0, padx=(0, 4), pady=3, sticky="w")
    ttk.Entry(abs_frame, textvariable=x_var, width=12).grid(row=0, column=1, padx=(0, 16), pady=3, sticky="ew")
    ttk.Label(abs_frame, text="Y:").grid(row=0, column=2, padx=(0, 4), pady=3, sticky="w")
    ttk.Entry(abs_frame, textvariable=y_var, width=12).grid(row=0, column=3, padx=(0, 16), pady=3, sticky="ew")
    ttk.Label(abs_frame, text="Z:").grid(row=0, column=4, padx=(0, 4), pady=3, sticky="w")
    ttk.Entry(abs_frame, textvariable=z_var, width=12).grid(row=0, column=5, pady=3, sticky="ew")

    button_frame = ttk.Frame(root)
    button_frame.grid(row=6, column=0, sticky="ew")
    for col in range(3):
        button_frame.grid_columnconfigure(col, weight=1)

    def take_current_position(show_warning: bool = True) -> None:
        x, y, z = _xyz_state_values(xyz_state_getter)
        if x is None or y is None or z is None:
            if show_warning:
                messagebox.showwarning("XYZ bedienen", "Keine aktuelle XYZ-Position vorhanden.", parent=dialog)
            return
        x_var.set(f"{x:.3f}")
        y_var.set(f"{y:.3f}")
        z_var.set(f"{z:.3f}")

    def move_absolute() -> None:
        x = parse_float(x_var.get(), "X")
        y = parse_float(y_var.get(), "Y")
        z = parse_float(z_var.get(), "Z")
        feed = parse_float(feed_xy_var.get(), "Feedrate XY")
        if x is None or y is None or z is None or feed is None:
            return
        log(f"XYZ fahre absolut: X={x:.3f}, Y={y:.3f}, Z={z:.3f}, Feedrate={feed:.0f}")
        send_xyz_command("move_absolute", x=x, y=y, z=z, feedrate=feed)
        set_current_action("XYZ-Fahrbefehl gesendet.")

    take_position_button = ttk.Button(
        button_frame,
        text="Aktuelle Position übernehmen",
        command=take_current_position,
    )
    take_position_button.grid(row=0, column=0, padx=(0, 6), sticky="ew")
    absolute_move_button = ttk.Button(
        button_frame,
        text="Absolute Position anfahren",
        command=move_absolute,
    )
    absolute_move_button.grid(row=0, column=1, padx=6, sticky="ew")
    close_button = ttk.Button(button_frame, text="Schließen", command=dialog.destroy)
    close_button.grid(
        row=0, column=2, padx=(6, 0), sticky="ew"
    )

    homing_buttons = [home_all_button, home_x_button, home_y_button, home_z_button]
    position_buttons = [read_position_button, take_position_button]

    def update_state() -> None:
        if not dialog.winfo_exists():
            return
        state = xyz_state_getter()
        connected = bool(state is not None and getattr(state, "connected", False))
        busy = bool(state is not None and getattr(state, "busy", False))
        homed = bool(state is not None and getattr(state, "homed", False))
        homed_x = bool(state is not None and getattr(state, "homed_x", homed))
        homed_y = bool(state is not None and getattr(state, "homed_y", homed))
        homed_z = bool(state is not None and getattr(state, "homed_z", homed))
        port = getattr(state, "port", None) if state is not None else None
        connection_var.set(
            f"Verbindung: {'verbunden' if connected else 'nicht verbunden'}"
            + (f" ({port})" if connected and port else "")
            + (" | beschäftigt" if busy else "")
        )

        for axis in ("X", "Y", "Z"):
            axis_homed = bool(
                state is not None
                and getattr(state, f"homed_{axis.lower()}", homed)
            )
            axis_indicators[axis].configure(
                foreground="#1f9d55" if axis_homed else "#c62828"
            )
        pos_var.set(_format_xyz_state(xyz_state_getter))

        connect_button.configure(state="normal" if not connected and not busy else "disabled")
        disconnect_button.configure(state="normal" if connected and not busy else "disabled")
        for button in homing_buttons:
            button.configure(state="normal" if connected and not busy else "disabled")
        for button in position_buttons:
            button.configure(state="normal" if connected and not busy else "disabled")
        move_buttons[0].configure(state="normal" if connected and homed_x and not busy else "disabled")
        move_buttons[3].configure(state="normal" if connected and homed_x and not busy else "disabled")
        move_buttons[1].configure(state="normal" if connected and homed_y and not busy else "disabled")
        move_buttons[2].configure(state="normal" if connected and homed_y and not busy else "disabled")
        move_buttons[4].configure(state="normal" if connected and homed_z and not busy else "disabled")
        move_buttons[5].configure(state="normal" if connected and homed_z and not busy else "disabled")
        center_button.configure(
            state="normal" if connected and homed_x and homed_y and not busy else "disabled"
        )
        absolute_move_button.configure(
            state="normal" if connected and homed_x and homed_y and homed_z and not busy else "disabled"
        )

        dialog.after(200, update_state)

    take_current_position(show_warning=False)
    update_state()
    dialog.bind("<Escape>", lambda _event: dialog.destroy())
    dialog.protocol("WM_DELETE_WINDOW", dialog.destroy)
    set_enter_default(dialog, close_button)
    parent.wait_window(dialog)


def _config_float(config: Any, section: str, name: str, default: float) -> float:
    try:
        return float(getattr(getattr(config, section), name))
    except Exception:
        return default


def _xyz_state_values(xyz_state_getter: StateGetter) -> tuple[float | None, float | None, float | None]:
    state = xyz_state_getter()
    if state is None:
        return None, None, None
    return getattr(state, "x", None), getattr(state, "y", None), getattr(state, "z", None)


def _format_xyz_state(xyz_state_getter: StateGetter) -> str:
    x, y, z = _xyz_state_values(xyz_state_getter)
    if x is None or y is None or z is None:
        return "X=---.---   Y=---.---   Z=---.---"
    return f"X={x:8.3f} mm   Y={y:8.3f} mm   Z={z:8.3f} mm"


def _center_window(parent: tk.Misc, window: tk.Toplevel, width: int, height: int) -> None:
    parent.update_idletasks()
    try:
        parent_x = parent.winfo_x()
        parent_y = parent.winfo_y()
        parent_w = parent.winfo_width()
        parent_h = parent.winfo_height()
    except Exception:
        parent_x = parent_y = 0
        parent_w = width
        parent_h = height
    x = parent_x + max((parent_w - width) // 2, 0)
    y = parent_y + max((parent_h - height) // 2, 0)
    window.geometry(f"{width}x{height}+{x}+{y}")

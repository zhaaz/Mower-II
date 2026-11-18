"""Definiert den gemeinsam genutzten Verbindungs-, Positions- und Homingzustand der XYZ-Achsen."""

# xyz_robot_state.py

from dataclasses import dataclass


@dataclass
class XYZRobotState:
    connected: bool = False
    homed: bool = False
    homed_x: bool = False
    homed_y: bool = False
    homed_z: bool = False
    busy: bool = False

    status_text: str = "Not Connected"
    error_text: str | None = None

    x: float | None = None
    y: float | None = None
    z: float | None = None

    port: str | None = None
    baudrate: int | None = None

    def clear_position(self) -> None:
        self.x = None
        self.y = None
        self.z = None

    def set_position(self, position: dict[str, float]) -> None:
        self.x = position.get("X")
        self.y = position.get("Y")
        self.z = position.get("Z")

    def clear_homing(self) -> None:
        self.homed_x = False
        self.homed_y = False
        self.homed_z = False
        self.homed = False

    def set_axis_homed(self, axis: str) -> None:
        normalized = axis.upper()
        if normalized not in {"X", "Y", "Z"}:
            raise ValueError(f"Unbekannte XYZ-Achse: {axis}")
        setattr(self, f"homed_{normalized.lower()}", True)
        self.homed = self.homed_x and self.homed_y and self.homed_z

    def clear_axis_homing(self, axis: str) -> None:
        normalized = axis.upper()
        if normalized not in {"X", "Y", "Z"}:
            raise ValueError(f"Unbekannte XYZ-Achse: {axis}")
        setattr(self, f"homed_{normalized.lower()}", False)
        self.homed = False

    def set_all_homed(self) -> None:
        self.homed_x = True
        self.homed_y = True
        self.homed_z = True
        self.homed = True

"""Lädt und speichert Projekte sowie Standard- und Full-Exportdateien."""

from __future__ import annotations

import json
from dataclasses import asdict, is_dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

try:
    from config.mower_config import CONFIG
except Exception:  # pragma: no cover - fallback for isolated tests
    CONFIG = None

PROJECT_FORMAT = "mower_project"
PROJECT_VERSION = 1

_POINT_FIELDS = (
    "name",
    "x",
    "y",
    "z",
    "marker_code",
    "marker_shape",
    "remark",
    "marked",
    "marking_count",
    "reachable",
    "last_robot_x",
    "last_robot_y",
    "residual_mm",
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
    "marking_state",
    "marking_state_updated_at",
    "marking_error",
)


def point_to_dict(point: Any) -> dict[str, Any]:
    """Serializes a stakeout point defensively without depending on its exact class."""
    if is_dataclass(point):
        data = asdict(point)
    else:
        data = {}

    for field in _POINT_FIELDS:
        if hasattr(point, field):
            value = getattr(point, field)
            try:
                json.dumps(value)
            except TypeError:
                value = str(value)
            data[field] = value

    return data


def point_from_dict(data: dict[str, Any], point_class: type[Any]) -> Any:
    """Creates a StakeoutPoint while tolerating constructor differences."""
    base = {
        "name": str(data.get("name", "")),
        "x": float(data.get("x", 0.0)),
        "y": float(data.get("y", 0.0)),
        "z": float(data.get("z", 0.0)),
    }

    optional = {
        "marker_code": data.get("marker_code"),
        "marker_shape": data.get("marker_shape"),
        "remark": data.get("remark", ""),
        "marked": bool(data.get("marked", False)),
    }

    attempts = [
        {**base, **{k: v for k, v in optional.items() if v is not None}},
        {**base, "remark": optional["remark"], "marked": optional["marked"]},
        base,
    ]

    last_error: Exception | None = None
    for kwargs in attempts:
        try:
            point = point_class(**kwargs)
            break
        except Exception as exc:  # constructor signatures can differ
            last_error = exc
    else:
        raise RuntimeError(f"Punkt konnte nicht erzeugt werden: {base['name']} ({last_error})")

    for key, value in data.items():
        try:
            setattr(point, key, value)
        except Exception:
            pass

    return point


def build_settings_snapshot(config: Any | None = None) -> dict[str, Any]:
    cfg = config if config is not None else CONFIG
    if cfg is None:
        return {}

    marker = getattr(cfg, "marker", None)
    transformation = getattr(cfg, "transformation", None)
    xyz = getattr(cfg, "xyz", None)
    tracker = getattr(cfg, "tracker", None)
    arn = getattr(cfg, "arn", None)
    murata = getattr(cfg, "murata", None)

    return {
        "xyz": _object_fields(
            xyz,
            [
                "x_min",
                "x_max",
                "y_min",
                "y_max",
                "z_min",
                "z_max",
                "default_feedrate",
                "fast_feedrate",
                "tolerance_mm",
                "home_z_before_transformation",
                "home_z_before_each_marking",
            ],
        ),
        "tracker": _object_fields(
            tracker,
            [
                "udp_port",
                "capture_timeout_s",
                "capture_settle_time_s",
                "stable_threshold_mm",
                "stable_required_count",
                "stable_min_duration_s",
                "ccr_radius_mm",
            ],
        ),
        "marker": _object_fields(
            marker,
            [
                "shape",
                "size_mm",
                "text_height_mm",
                "angle_deg",
                "align_to_tracker_axes",
                "measure_after_marking",
                "z_mark_mm",
                "z_clear_mm",
                "z_travel_mm",
            ],
        ),
        "transformation": _object_fields(
            transformation,
            [
                "marker_to_reflector_robot",
                "gyro_invalid_threshold_deg",
                "very_good_rms_mm",
                "very_good_max_residual_mm",
                "good_rms_mm",
                "good_max_residual_mm",
                "ok_rms_mm",
                "ok_max_residual_mm",
                "calibration_points",
                "calibration_random_radius_mm",
                "minimum_required_measurements",
                "min_geometry_rank",
                "allow_scale",
                "max_scale_deviation",
            ],
        ),
        "arn": _object_fields(
            arn,
            ["kp", "max_speed_deg_s", "deadband_deg", "command_interval_ms", "direction_sign"],
        ),
        "murata": _object_fields(
            murata,
            ["default_drift_seconds", "direction_sign"],
        ),
    }


def _object_fields(obj: Any, names: list[str]) -> dict[str, Any]:
    if obj is None:
        return {}
    result: dict[str, Any] = {}
    for name in names:
        if hasattr(obj, name):
            value = getattr(obj, name)
            if isinstance(value, tuple):
                value = list(value)
            result[name] = value
    return result


def build_project_data(
    *,
    points: list[Any],
    status: dict[str, Any] | None = None,
    config: Any | None = None,
) -> dict[str, Any]:
    return {
        "format": PROJECT_FORMAT,
        "version": PROJECT_VERSION,
        "saved_at": datetime.now().isoformat(timespec="seconds"),
        "points": [point_to_dict(point) for point in points],
        "status": status or {},
        "settings_snapshot": build_settings_snapshot(config),
    }


def save_project_file(
    *,
    path: str | Path,
    points: list[Any],
    status: dict[str, Any] | None = None,
    config: Any | None = None,
) -> None:
    target = Path(path)
    data = build_project_data(points=points, status=status, config=config)
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text(json.dumps(data, indent=4, ensure_ascii=False), encoding="utf-8")


def load_project_file(*, path: str | Path, point_class: type[Any]) -> tuple[list[Any], dict[str, Any]]:
    source = Path(path)
    data = json.loads(source.read_text(encoding="utf-8"))

    if data.get("format") != PROJECT_FORMAT:
        raise ValueError("Keine gueltige Mower-II-Projektdatei.")

    points = [point_from_dict(item, point_class) for item in data.get("points", [])]
    return points, data


def export_points_txt(
    *,
    path: str | Path,
    points: list[Any],
    project_path: str | Path | None = None,
) -> None:
    """Export points in the documented, directly re-importable format."""
    target = Path(path)
    lines = _point_export_header(
        title="Mower II Punktexport",
        project_path=project_path,
        columns='Punkt-ID X Y Z Markierungsart "Markierungstext"',
    )
    lines.extend(_format_import_point(point) for point in points)

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def export_project_txt(
    *,
    path: str | Path,
    points: list[Any],
    status: dict[str, Any] | None = None,
    config: Any | None = None,
    project_path: str | Path | None = None,
) -> None:
    """Export point data plus the operational marking and measurement results."""
    del status, config  # Signatur bleibt kompatibel zu bestehenden Aufrufern.
    target = Path(path)
    header = [
        "Punkt-ID", "X", "Y", "Z", "Markierungsart", "Markierungstext",
        "Status", "Messzeit", "Mess-X", "Mess-Y", "Mess-Z",
        "dX", "dY", "dZ", "d2D", "d3D", "Messung gültig",
        "Messversuche", "Hinweis",
    ]
    lines = _point_export_header(
        title="Mower II Full Export",
        project_path=project_path,
        columns=";".join(header),
    )
    lines.append(";".join(header))
    for point in points:
        row = [
            getattr(point, "name", ""),
            getattr(point, "x", ""),
            getattr(point, "y", ""),
            getattr(point, "z", ""),
            getattr(point, "marker_code", ""),
            f'"{_format_quoted_text(getattr(point, "remark", ""))}"',
            _export_status(point),
            getattr(point, "measured_at", ""),
            getattr(point, "measured_marker_lt_x", ""),
            getattr(point, "measured_marker_lt_y", ""),
            getattr(point, "measured_marker_lt_z", ""),
            getattr(point, "measurement_dx", ""),
            getattr(point, "measurement_dy", ""),
            getattr(point, "measurement_dz", ""),
            getattr(point, "measurement_d2d", ""),
            getattr(point, "measurement_d3d", ""),
            _format_measurement_valid(getattr(point, "measurement_valid", None)),
            getattr(point, "measurement_attempts", ""),
            getattr(point, "measurement_warning", ""),
        ]
        lines.append(";".join(_format_value(value) for value in row))

    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_text("\n".join(lines) + "\n", encoding="utf-8")


def _point_export_header(
    *,
    title: str,
    project_path: str | Path | None,
    columns: str,
) -> list[str]:
    return [
        f"// {title}",
        f"// Exportiert am: {datetime.now().strftime('%d.%m.%Y %H:%M:%S')}",
        f"// Projekt: {Path(project_path).name if project_path else '-'}",
        "// Koordinatensystem: LT / Projektkoordinaten",
        "// Einheit: mm",
        f"// Spalten: {columns}",
        "",
    ]


def _format_import_point(point: Any) -> str:
    name = _format_point_text(getattr(point, "name", ""))
    x = _format_value(getattr(point, "x", ""))
    y = _format_value(getattr(point, "y", ""))
    z = _format_value(getattr(point, "z", ""))
    marker_code = _format_value(getattr(point, "marker_code", 1))
    remark = _format_quoted_text(getattr(point, "remark", ""))
    return f'{name}  {x}  {y}  {z}  {marker_code}  "{remark}"'


def _format_point_text(value: Any) -> str:
    return str(value).replace("\r", " ").replace("\n", " ").replace("\t", " ").strip()


def _format_quoted_text(value: Any) -> str:
    return _format_point_text(value).replace('"', "'")


def _export_status(point: Any) -> str:
    state = str(getattr(point, "marking_state", "") or "")
    if state == "marked_measurement_failed":
        return "markiert, Messung fehlgeschlagen"
    if bool(getattr(point, "marked", False)) and bool(getattr(point, "measured_after_marking", False)):
        return "markiert und gemessen"
    if bool(getattr(point, "marked", False)):
        return "markiert"
    return "nicht markiert"


def _format_measurement_valid(value: Any) -> str:
    if value is True:
        return "ja"
    if value is False:
        return "nein"
    return ""


def _format_value(value: Any) -> str:
    if value is None:
        return ""
    if isinstance(value, float):
        return f"{value:.6f}"
    if isinstance(value, (list, tuple)):
        return ", ".join(_format_value(item) for item in value)
    return str(value).replace("\n", " ").replace(";", ",")

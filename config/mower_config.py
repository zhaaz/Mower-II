"""Lädt, validiert, migriert und speichert die typisierte Laufzeitkonfiguration."""

# config/mower_config.py

from __future__ import annotations

import json
import shutil
import sys
from dataclasses import dataclass, asdict
from pathlib import Path
from typing import Any


# --------------------------------------------------
# Dataclasses
# --------------------------------------------------

@dataclass
class XYZConfig:
    port: str = "COM5"
    baudrate: int = 115200

    x_min: float = 0.0
    x_max: float = 500.0

    y_min: float = 0.0
    y_max: float = 450.0

    z_min: float = 150.0
    z_max: float = 200.0

    default_feedrate: float = 1500.0
    fast_feedrate: float = 6000.0
    feedrate_z: float = 900.0

    tolerance_mm: float = 0.05

    # Vor jeder Transformation nur die Z-Achse neu referenzieren und danach
    # auf die sichere Fahrhoehe fahren. So wird ein moeglicher Schrittverlust
    # der Z-Achse nicht in die Transformationsfahrt uebernommen.
    home_z_before_transformation: bool = True

    # Referenziert die Z-Achse unmittelbar vor jedem Markierauftrag neu.
    # Dadurch koennen sich moegliche Schrittverluste nicht von einer
    # Markierung auf die naechste uebertragen.
    home_z_before_each_marking: bool = True


@dataclass
class TrackerConfig:
    udp_port: int = 10000

    capture_timeout_s: float = 10.0
    capture_settle_time_s: float = 0.5

    stable_threshold_mm: float = 0.1
    stable_required_count: int = 3
    stable_min_duration_s: float = 0.0

    ccr_radius_mm: float = 19.05


@dataclass
class MurataConfig:
    port: str = "COM9"
    baudrate: int = 115200
    default_drift_seconds: float = 10.0

    # Vorzeichen fuer den im Mower verwendeten Winkel. Falls der Winkel bei
    # der endgueltigen Einbaulage in die falsche Richtung laeuft, auf -1.0
    # setzen.
    direction_sign: float = 1.0


@dataclass
class GyemsConfig:
    port: str = "COM4"
    baudrate: int = 115200
    motor_id: int = 1


@dataclass
class ArnConfig:
    # Proportionalfaktor fuer die aktive Reflektornachfuehrung.
    # speed_cmd_deg_s = kp * error_deg
    kp: float = 5.0

    # Maximale GYEMS-Geschwindigkeit im ARN-Betrieb [deg/s].
    max_speed_deg_s: float = 45.0

    # Totband gegen Zittern um die Sollrichtung [deg].
    deadband_deg: float = 0.5

    # Mindestabstand zwischen Speed-Kommandos [ms].
    command_interval_ms: int = 200

    # Vorzeichen fuer die Umrechnung der geometrischen Sollrichtung in
    # GYEMS-Motorwinkel. Bei umgekehrter Mechanik auf -1.0 setzen.
    direction_sign: float = 1.0


@dataclass
class MarkerConfig:
    shape: str = "plus"

    size_mm: float = 80.0

    text_height_mm: float = 8.0

    angle_deg: float = 0.0

    # Zuletzt verwendete Beschriftung im Absteckdialog. Erlaubte Werte:
    # "Keine", "Punktnummer" und "Bemerkung".
    label_mode: str = "Punktnummer"

    # Wenn aktiv, werden Markerformen und Beschriftungen an der
    # X-Achse des Lasertracker-Koordinatensystems ausgerichtet.
    # CONFIG.marker.angle_deg bleibt ein zusaetzlicher Winkeloffset.
    align_to_tracker_axes: bool = False

    # Wenn aktiv, wird nach jeder Markierung automatisch der obere Reflektor
    # gemessen und daraus die geschaetzte Markierpunktposition berechnet.
    measure_after_marking: bool = False

    # Markierhoehen der Z-Achse [mm].
    # Alle drei Werte sind echte Config-Parameter.
    # Z_MARK = Stift unten / Markierkontakt.
    # Z_CLEAR = kurze Abhebehoehe zwischen Linien.
    # Z_TRAVEL = sichere Fahrhoehe fuer laengere XY-Bewegungen.
    z_mark_mm: float = 166.0
    z_clear_mm: float = 171.0
    z_travel_mm: float = 176.0


@dataclass
class TransformationConfig:
    marker_to_reflector_robot: tuple[float, float, float] = (
        -34.258937,
        -2.728703,
        300.037719,
    )

    # Maximale zulaessige Murata-Winkelaenderung nach einer gueltigen
    # Transformation. Wird der Betrag ueberschritten, wird die
    # Transformation invalidiert.
    gyro_invalid_threshold_deg: float = 0.03

    # Qualitaetsgrenzen der Transformation [mm]. Fuer jede Stufe muessen
    # sowohl RMS als auch maximale Restklaffung innerhalb des Grenzwerts
    # liegen. Alles bis einschliesslich OK wird technisch freigegeben.
    very_good_rms_mm: float = 0.05
    very_good_max_residual_mm: float = 0.10

    good_rms_mm: float = 0.10
    good_max_residual_mm: float = 0.20

    ok_rms_mm: float = 0.25
    ok_max_residual_mm: float = 0.50

    # Parameter des Transformationsworkflows.
    calibration_points: tuple[tuple[str, float, float], ...] = (
        ("K1", 100.0, 100.0),
        ("K2", 100.0, 350.0),
        ("K3", 350.0, 350.0),
        ("K4", 400.0, 100.0),
        ("K5", 200.0, 200.0),
    )
    calibration_random_radius_mm: float = 50.0
    minimum_required_measurements: int = 4
    min_geometry_rank: int = 2

    # Bei allow_scale=true wird der Massstab geschaetzt, aber nur innerhalb
    # der maximalen Abweichung von 1.0 akzeptiert. 0.0005 entspricht 0.05 %.
    allow_scale: bool = True
    max_scale_deviation: float = 0.0005


@dataclass
class PathsConfig:
    """
    Zentrale Projektpfade.

    Relative Pfade werden vom Projektroot aus interpretiert.
    Absolute Pfade bleiben absolute Pfade.
    """

    tracker_station_file: str = "data/tracker/tracker_station.txt"
    log_dir: str = "data/logs"
    measurement_plans_dir: str = "data/punktdateien"
    calibration_results_dir: str = "data/kalibrierung"
    projects_dir: str = "data/projekte"
    exports_dir: str = "data/export"


@dataclass
class MowerConfig:
    xyz: XYZConfig
    tracker: TrackerConfig
    murata: MurataConfig
    gyems: GyemsConfig
    arn: ArnConfig
    marker: MarkerConfig
    transformation: TransformationConfig
    paths: PathsConfig


# --------------------------------------------------
# Defaults
# --------------------------------------------------

DEFAULT_CONFIG = MowerConfig(
    xyz=XYZConfig(),
    tracker=TrackerConfig(),
    murata=MurataConfig(),
    gyems=GyemsConfig(),
    arn=ArnConfig(),
    marker=MarkerConfig(),
    transformation=TransformationConfig(),
    paths=PathsConfig(),
)


# --------------------------------------------------
# Laufzeitpfade
# --------------------------------------------------

def get_application_root() -> Path:
    """Liefert im Quellbetrieb den Projektordner, in der EXE den EXE-Ordner."""
    if bool(getattr(sys, "frozen", False)):
        return Path(sys.executable).resolve().parent
    return Path(__file__).resolve().parents[1]


APPLICATION_ROOT = get_application_root()
DATA_DIR = APPLICATION_ROOT / "data"
CONFIG_PATH = DATA_DIR / "config" / "mower_config.json"
PACKAGED_CONFIG_PATH = Path(__file__).with_name("mower_config.json")
CONFIG_TEMPLATE_PATH = Path(__file__).with_name("mower_config.example.json")


def resolve_runtime_path(value: str | Path) -> Path:
    """Loest relative Configpfade gegen Projekt- bzw. EXE-Ordner auf."""
    path = Path(value)
    if path.is_absolute():
        return path
    return APPLICATION_ROOT / path


def ensure_runtime_directories() -> None:
    """Erzeugt die sichtbare, beschreibbare Datenstruktur der Anwendung."""
    for relative in (
        "config",
        "tracker",
        "punktdateien",
        "export",
        "kalibrierung/marker_offset",
        "kalibrierung/historie",
        "projekte/autosave",
        "logs",
    ):
        (DATA_DIR / relative).mkdir(parents=True, exist_ok=True)

    legacy_station = DATA_DIR / "tracker_station.txt"
    new_station = DATA_DIR / "tracker" / "tracker_station.txt"
    if legacy_station.exists() and not new_station.exists():
        shutil.copy2(legacy_station, new_station)


class ConfigValidationError(ValueError):
    """Fasst alle erkannten Konfigurationsfehler verständlich zusammen."""


# --------------------------------------------------
# Hilfsfunktionen
# --------------------------------------------------

def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
    """
    Liefert einen Config-Abschnitt oder ein leeres Dict.

    Dadurch bleiben alte JSON-Dateien ohne neue Abschnitte kompatibel.
    """
    value = data.get(name, {})
    if isinstance(value, dict):
        return value
    return {}


def _as_tuple3(value: Any) -> tuple[float, float, float]:
    """
    Wandelt JSON-Listen oder Tupel in ein 3er-Float-Tupel um.
    """
    if not isinstance(value, (list, tuple)) or len(value) != 3:
        return DEFAULT_CONFIG.transformation.marker_to_reflector_robot

    return (float(value[0]), float(value[1]), float(value[2]))


def _as_calibration_points(value: Any) -> tuple[tuple[str, float, float], ...]:
    if not isinstance(value, (list, tuple)):
        return DEFAULT_CONFIG.transformation.calibration_points

    points: list[tuple[str, float, float]] = []
    for index, item in enumerate(value, start=1):
        if not isinstance(item, (list, tuple)) or len(item) != 3:
            raise ConfigValidationError(
                "Ungültiger Transformationspunkt "
                f"{index}: erwartet wird [Name, X, Y]."
            )
        points.append((str(item[0]), float(item[1]), float(item[2])))
    return tuple(points)


def _migrate_legacy_paths(paths_data: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """Uebernimmt bekannte alte Pfade in die neue externe Datenstruktur."""
    migrated = dict(paths_data)
    changed = False

    tracker_value = str(migrated.get("tracker_station_file", "")).strip()
    normalized_tracker = tracker_value.replace("\\", "/").rstrip("/").lower()
    if not tracker_value or normalized_tracker.endswith("/data/tracker_station.txt") or normalized_tracker == "data/tracker_station.txt":
        migrated["tracker_station_file"] = "data/tracker/tracker_station.txt"
        changed = tracker_value != migrated["tracker_station_file"]

    replacements = {
        "log_dir": ({"logs"}, "data/logs"),
        "measurement_plans_dir": (
            {"measurement_plans", "data/messungen/messplaene"},
            "data/punktdateien",
        ),
        "calibration_results_dir": (
            {"data/messungen/kalibrierung"},
            "data/kalibrierung",
        ),
    }
    for key, (legacy_values, new_value) in replacements.items():
        current = str(migrated.get(key, "")).strip().replace("\\", "/").rstrip("/")
        if not current or current in legacy_values:
            if migrated.get(key) != new_value:
                migrated[key] = new_value
                changed = True

    for key, value in (
        ("calibration_results_dir", "data/kalibrierung"),
        ("projects_dir", "data/projekte"),
        ("exports_dir", "data/export"),
    ):
        if key not in migrated:
            migrated[key] = value
            changed = True

    return migrated, changed


def validate_config(config: MowerConfig) -> None:
    """Prüft sicherheits- und ablaufrelevante Configwerte beim Programmstart."""
    errors: list[str] = []

    def number(value: Any, label: str) -> float | None:
        try:
            return float(value)
        except (TypeError, ValueError):
            errors.append(f"{label} muss eine Zahl sein.")
            return None

    def positive(value: Any, label: str, *, allow_zero: bool = False) -> float | None:
        result = number(value, label)
        if result is not None:
            valid = result >= 0.0 if allow_zero else result > 0.0
            if not valid:
                relation = "größer oder gleich 0" if allow_zero else "größer als 0"
                errors.append(f"{label} muss {relation} sein.")
        return result

    for label, port in (
        ("xyz.port", config.xyz.port),
        ("murata.port", config.murata.port),
        ("gyems.port", config.gyems.port),
    ):
        if not isinstance(port, str) or not port.strip():
            errors.append(f"{label} darf nicht leer sein.")

    for name in (
        "tracker_station_file",
        "log_dir",
        "measurement_plans_dir",
        "calibration_results_dir",
        "projects_dir",
        "exports_dir",
    ):
        value = getattr(config.paths, name, "")
        if not isinstance(value, str) or not value.strip():
            errors.append(f"paths.{name} darf nicht leer sein.")

    positive(config.xyz.baudrate, "xyz.baudrate")
    positive(config.xyz.default_feedrate, "xyz.default_feedrate")
    positive(config.xyz.fast_feedrate, "xyz.fast_feedrate")
    positive(config.xyz.feedrate_z, "xyz.feedrate_z")
    positive(config.xyz.tolerance_mm, "xyz.tolerance_mm")

    axis_limits: dict[str, tuple[float | None, float | None]] = {}
    for axis in ("x", "y", "z"):
        lower = number(getattr(config.xyz, f"{axis}_min"), f"xyz.{axis}_min")
        upper = number(getattr(config.xyz, f"{axis}_max"), f"xyz.{axis}_max")
        axis_limits[axis] = (lower, upper)
        if lower is not None and upper is not None and lower >= upper:
            errors.append(f"xyz.{axis}_min muss kleiner als xyz.{axis}_max sein.")

    if not isinstance(config.xyz.home_z_before_transformation, bool):
        errors.append("xyz.home_z_before_transformation muss true oder false sein.")
    if not isinstance(config.xyz.home_z_before_each_marking, bool):
        errors.append("xyz.home_z_before_each_marking muss true oder false sein.")

    try:
        udp_port = int(config.tracker.udp_port)
        if not 1 <= udp_port <= 65535:
            errors.append("tracker.udp_port muss zwischen 1 und 65535 liegen.")
    except (TypeError, ValueError):
        errors.append("tracker.udp_port muss eine ganze Zahl sein.")
    positive(config.tracker.capture_timeout_s, "tracker.capture_timeout_s")
    positive(
        config.tracker.capture_settle_time_s,
        "tracker.capture_settle_time_s",
        allow_zero=True,
    )
    positive(config.tracker.stable_threshold_mm, "tracker.stable_threshold_mm")
    positive(
        config.tracker.stable_min_duration_s,
        "tracker.stable_min_duration_s",
        allow_zero=True,
    )
    try:
        stable_required_count = int(config.tracker.stable_required_count)
        if stable_required_count < 2:
            errors.append("tracker.stable_required_count muss mindestens 2 sein.")
    except (TypeError, ValueError):
        errors.append("tracker.stable_required_count muss eine ganze Zahl sein.")
    positive(config.tracker.ccr_radius_mm, "tracker.ccr_radius_mm")

    positive(config.murata.baudrate, "murata.baudrate")
    positive(config.murata.default_drift_seconds, "murata.default_drift_seconds")
    positive(config.gyems.baudrate, "gyems.baudrate")
    positive(config.gyems.motor_id, "gyems.motor_id")

    positive(config.arn.kp, "arn.kp", allow_zero=True)
    positive(config.arn.max_speed_deg_s, "arn.max_speed_deg_s", allow_zero=True)
    positive(config.arn.deadband_deg, "arn.deadband_deg", allow_zero=True)
    positive(config.arn.command_interval_ms, "arn.command_interval_ms")
    arn_direction = number(config.arn.direction_sign, "arn.direction_sign")
    if arn_direction == 0.0:
        errors.append("arn.direction_sign darf nicht 0 sein.")

    positive(config.marker.size_mm, "marker.size_mm")
    text_height_mm = positive(config.marker.text_height_mm, "marker.text_height_mm")
    if text_height_mm is not None and text_height_mm > 50.0:
        errors.append("marker.text_height_mm darf höchstens 50 mm betragen.")
    from XYZ_Robot.marker_shapes import MARKER_SHAPES
    if config.marker.shape not in MARKER_SHAPES or config.marker.shape == "none":
        errors.append("marker.shape enthält keine unterstützte Markierungsart.")
    if config.marker.label_mode not in {"Keine", "Punktnummer", "Bemerkung"}:
        errors.append(
            "marker.label_mode muss Keine, Punktnummer oder Bemerkung sein."
        )
    z_values = {
        "marker.z_mark_mm": number(config.marker.z_mark_mm, "marker.z_mark_mm"),
        "marker.z_clear_mm": number(config.marker.z_clear_mm, "marker.z_clear_mm"),
        "marker.z_travel_mm": number(config.marker.z_travel_mm, "marker.z_travel_mm"),
    }
    z_min, z_max = axis_limits["z"]
    if z_min is not None and z_max is not None:
        for label, value in z_values.items():
            if value is not None and not z_min <= value <= z_max:
                errors.append(f"{label} muss innerhalb des Z-Arbeitsraums liegen.")
    if all(value is not None for value in z_values.values()):
        z_mark = float(z_values["marker.z_mark_mm"])
        z_clear = float(z_values["marker.z_clear_mm"])
        z_travel = float(z_values["marker.z_travel_mm"])
        if not z_mark <= z_clear <= z_travel:
            errors.append("Es muss Z_MARK <= Z_CLEAR <= Z_TRAVEL gelten.")

    trafo = config.transformation
    positive(trafo.gyro_invalid_threshold_deg, "transformation.gyro_invalid_threshold_deg")
    quality_values = {
        "very_good_rms_mm": positive(trafo.very_good_rms_mm, "transformation.very_good_rms_mm", allow_zero=True),
        "good_rms_mm": positive(trafo.good_rms_mm, "transformation.good_rms_mm", allow_zero=True),
        "ok_rms_mm": positive(trafo.ok_rms_mm, "transformation.ok_rms_mm", allow_zero=True),
        "very_good_max_residual_mm": positive(trafo.very_good_max_residual_mm, "transformation.very_good_max_residual_mm", allow_zero=True),
        "good_max_residual_mm": positive(trafo.good_max_residual_mm, "transformation.good_max_residual_mm", allow_zero=True),
        "ok_max_residual_mm": positive(trafo.ok_max_residual_mm, "transformation.ok_max_residual_mm", allow_zero=True),
    }
    rms_order = [quality_values[name] for name in ("very_good_rms_mm", "good_rms_mm", "ok_rms_mm")]
    max_order = [quality_values[name] for name in ("very_good_max_residual_mm", "good_max_residual_mm", "ok_max_residual_mm")]
    if all(value is not None for value in rms_order) and not rms_order[0] <= rms_order[1] <= rms_order[2]:
        errors.append("RMS-Grenzen müssen SEHR GUT <= GUT <= OK erfüllen.")
    if all(value is not None for value in max_order) and not max_order[0] <= max_order[1] <= max_order[2]:
        errors.append("Max-Grenzen müssen SEHR GUT <= GUT <= OK erfüllen.")

    positive(trafo.calibration_random_radius_mm, "transformation.calibration_random_radius_mm", allow_zero=True)
    positive(trafo.max_scale_deviation, "transformation.max_scale_deviation", allow_zero=True)
    if not isinstance(trafo.allow_scale, bool):
        errors.append("transformation.allow_scale muss true oder false sein.")
    try:
        geometry_rank = int(trafo.min_geometry_rank)
        if geometry_rank not in (2, 3):
            errors.append("transformation.min_geometry_rank muss 2 oder 3 sein.")
    except (TypeError, ValueError):
        errors.append("transformation.min_geometry_rank muss 2 oder 3 sein.")

    points = trafo.calibration_points
    if len(points) < 3:
        errors.append("Mindestens drei Transformationspunkte müssen definiert sein.")
    names = [str(point[0]).strip() for point in points]
    if any(not name for name in names):
        errors.append("Transformationspunktnamen dürfen nicht leer sein.")
    if len(set(names)) != len(names):
        errors.append("Transformationspunktnamen müssen eindeutig sein.")
    try:
        minimum = int(trafo.minimum_required_measurements)
        if minimum < 3 or minimum > len(points):
            errors.append(
                "transformation.minimum_required_measurements muss zwischen 3 "
                "und der Anzahl der Transformationspunkte liegen."
            )
    except (TypeError, ValueError):
        errors.append("transformation.minimum_required_measurements muss eine ganze Zahl sein.")

    if errors:
        raise ConfigValidationError(
            "Ungültige mower_config.json:\n- " + "\n- ".join(errors)
        )


# --------------------------------------------------
# Laden
# --------------------------------------------------

def _prepare_external_config() -> None:
    ensure_runtime_directories()
    if CONFIG_PATH.exists():
        return

    if PACKAGED_CONFIG_PATH.exists():
        shutil.copy2(PACKAGED_CONFIG_PATH, CONFIG_PATH)
        return

    if CONFIG_TEMPLATE_PATH.exists():
        shutil.copy2(CONFIG_TEMPLATE_PATH, CONFIG_PATH)
        return

    CONFIG_PATH.write_text(
        json.dumps(asdict(DEFAULT_CONFIG), indent=4, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

def load_config() -> MowerConfig:
    _prepare_external_config()

    with CONFIG_PATH.open("r", encoding="utf-8") as f:
        data = json.load(f)

    xyz_data = _section(data, "xyz")
    tracker_data = _section(data, "tracker")
    murata_data = _section(data, "murata")
    gyems_data = _section(data, "gyems")
    arn_data = _section(data, "arn")
    marker_data = _section(data, "marker")
    transformation_data = _section(data, "transformation")
    paths_data, paths_migrated = _migrate_legacy_paths(_section(data, "paths"))

    transformation = TransformationConfig(
        **{
            **transformation_data,
            "marker_to_reflector_robot": _as_tuple3(
                transformation_data.get(
                    "marker_to_reflector_robot",
                    DEFAULT_CONFIG.transformation.marker_to_reflector_robot,
                )
            ),
            "calibration_points": _as_calibration_points(
                transformation_data.get(
                    "calibration_points",
                    DEFAULT_CONFIG.transformation.calibration_points,
                )
            ),
        }
    )

    config = MowerConfig(
        xyz=XYZConfig(**xyz_data),
        tracker=TrackerConfig(**tracker_data),
        murata=MurataConfig(**murata_data),
        gyems=GyemsConfig(**gyems_data),
        arn=ArnConfig(**arn_data),
        marker=MarkerConfig(**marker_data),
        transformation=transformation,
        paths=PathsConfig(**paths_data),
    )
    validate_config(config)
    if paths_migrated:
        save_config(config)
    return config


def reload_active_config() -> MowerConfig:
    """Lädt die JSON-Config neu und aktualisiert das aktive Objekt in-place.

    Viele Module importieren ``CONFIG`` direkt. Würde hier lediglich ein neues
    Objekt zugewiesen, behielten diese Module ihre alte Referenz. Deshalb
    werden die einzelnen Abschnitte des bestehenden Objekts ersetzt.

    Die neue Datei wird vollständig geladen und validiert, bevor die aktive
    Config verändert wird. Bei einem Fehler bleibt der bisherige Stand aktiv.
    """

    refreshed = load_config()
    for section_name in (
        "xyz",
        "tracker",
        "murata",
        "gyems",
        "arn",
        "marker",
        "transformation",
        "paths",
    ):
        setattr(CONFIG, section_name, getattr(refreshed, section_name))
    return CONFIG


# --------------------------------------------------
# Speichern
# --------------------------------------------------

def save_config(config: MowerConfig) -> None:
    data = asdict(config)
    CONFIG_PATH.parent.mkdir(parents=True, exist_ok=True)

    with CONFIG_PATH.open("w", encoding="utf-8") as f:
        json.dump(
            data,
            f,
            indent=4,
            ensure_ascii=False,
        )
        f.write("\n")


# --------------------------------------------------
# Komfortfunktionen
# --------------------------------------------------

def update_marker_to_reflector_robot(
    vector: tuple[float, float, float],
) -> None:
    config = load_config()

    config.transformation.marker_to_reflector_robot = vector

    save_config(config)


def update_marker_z_heights_mm(
    *,
    z_mark_mm: float,
    z_clear_mm: float,
    z_travel_mm: float,
) -> None:
    """Speichert die Markierhoehen Z_MARK, Z_CLEAR und Z_TRAVEL in mower_config.json."""

    config = load_config()
    config.marker.z_mark_mm = float(z_mark_mm)
    config.marker.z_clear_mm = float(z_clear_mm)
    config.marker.z_travel_mm = float(z_travel_mm)
    save_config(config)


def update_marker_z_mark_mm(z_mark_mm: float) -> None:
    """Kompatibilitaetsfunktion: speichert Z_MARK und behaelt Z_CLEAR/Z_TRAVEL bei."""

    config = load_config()
    config.marker.z_mark_mm = float(z_mark_mm)
    save_config(config)


def update_marker_align_to_tracker_axes(enabled: bool) -> None:
    """Speichert, ob Markierungen an der LT-X-Achse ausgerichtet werden."""

    config = load_config()
    config.marker.align_to_tracker_axes = bool(enabled)
    save_config(config)


def update_marker_measure_after_marking(enabled: bool) -> None:
    """Speichert, ob nach dem Markieren automatisch gemessen wird."""

    config = load_config()
    config.marker.measure_after_marking = bool(enabled)
    save_config(config)


def update_marker_label_mode(label_mode: str) -> None:
    """Speichert die zuletzt verwendete Beschriftung im Absteckdialog."""

    value = str(label_mode)
    if value not in {"Keine", "Punktnummer", "Bemerkung"}:
        raise ValueError(f"Unbekannte Beschriftung: {value}")
    config = load_config()
    config.marker.label_mode = value
    save_config(config)


def update_marker_defaults(
    *,
    shape: str,
    size_mm: float,
    text_height_mm: float,
) -> None:
    """Speichert Markierungsart und beide Groessen in der aktiven Config."""
    from XYZ_Robot.marker_shapes import MARKER_SHAPES

    normalized_shape = str(shape).strip()
    normalized_size = float(size_mm)
    normalized_text_height = float(text_height_mm)
    if normalized_shape not in MARKER_SHAPES or normalized_shape == "none":
        raise ValueError(f"Unbekannte Markierungsart: {shape}")
    if normalized_size <= 0.0:
        raise ValueError("Die Markierungsgröße muss größer als 0 mm sein.")
    if not 1.0 <= normalized_text_height <= 50.0:
        raise ValueError("Die Textgröße muss zwischen 1 und 50 mm liegen.")

    config = load_config()
    config.marker.shape = normalized_shape
    config.marker.size_mm = normalized_size
    config.marker.text_height_mm = normalized_text_height
    validate_config(config)
    save_config(config)

    CONFIG.marker.shape = normalized_shape
    CONFIG.marker.size_mm = normalized_size
    CONFIG.marker.text_height_mm = normalized_text_height


# --------------------------------------------------
# Globale aktive Config
# --------------------------------------------------

CONFIG = load_config()


"""Bewegungsfreie Geometrieprüfung für Markierungen und Beschriftungen."""

from __future__ import annotations

import math
from dataclasses import dataclass

from XYZ_Robot.marker_shapes import MARKER_CIRCLE_RADII, MARKER_SHAPES
from XYZ_Robot.stroke_font import STROKE_FONT


@dataclass(frozen=True)
class MarkingGeometryCheck:
    shape_fits: bool
    text_fits: bool
    shape_reason: str = ""
    text_reason: str = ""


def marker_bounding_radius(*, shape: str, marker_size: float) -> float:
    """Konservativer Radius für die grobe Live-Prüfung."""
    strokes = MARKER_SHAPES.get(shape)
    if strokes is None:
        return float("inf")
    local_radius = max(
        (math.hypot(x, y) for stroke in strokes for x, y in stroke),
        default=0.0,
    )
    circle_radius = max(MARKER_CIRCLE_RADII.get(shape, (0.0,)), default=0.0)
    return float(marker_size) * max(local_radius, circle_radius)


def check_marking_geometry(
        *,
        x: float,
        y: float,
        shape: str,
        marker_size: float,
        angle_deg: float,
        x_min: float,
        x_max: float,
        y_min: float,
        y_max: float,
        text: str = "",
        text_height: float = 8.0,
        text_offset: float = 6.0,
) -> MarkingGeometryCheck:
    """Prüft vollständige Symbol- und optional Textgeometrie gegen den Arbeitsraum."""
    if shape not in MARKER_SHAPES:
        return MarkingGeometryCheck(False, not bool(text), f"Unbekannte Markierungsform: {shape}")
    if marker_size <= 0.0:
        return MarkingGeometryCheck(False, not bool(text), "Markierungsgröße muss größer als 0 sein.")

    shape_points = _shape_points(shape, x, y, marker_size, angle_deg)
    shape_reason = _points_outside_reason(shape_points, x_min, x_max, y_min, y_max)
    if not shape_reason:
        for radius_factor in MARKER_CIRCLE_RADII.get(shape, ()):
            radius = marker_size * radius_factor
            shape_reason = _circle_outside_reason(x, y, radius, x_min, x_max, y_min, y_max)
            if shape_reason:
                break

    normalized_text = str(text or "")
    text_reason = ""
    if normalized_text:
        if text_height <= 0.0:
            text_reason = "Textgröße muss größer als 0 sein."
        else:
            angle_rad = math.radians(angle_deg)
            label_x = x + (marker_size / 2.0 + text_offset) * math.cos(angle_rad)
            label_y = y + (marker_size / 2.0 + text_offset) * math.sin(angle_rad)
            try:
                text_points = _text_points(
                    normalized_text,
                    label_x,
                    label_y,
                    text_height,
                    angle_deg,
                )
                text_reason = _points_outside_reason(text_points, x_min, x_max, y_min, y_max)
            except ValueError as exc:
                text_reason = str(exc)

    return MarkingGeometryCheck(
        shape_fits=not bool(shape_reason),
        text_fits=not bool(text_reason),
        shape_reason=shape_reason,
        text_reason=text_reason,
    )


def polygon_contains_circle(
        point: tuple[float, float],
        polygon: list[tuple[float, float]],
        radius: float,
) -> bool:
    """Konservative Grobprüfung: Mittelpunkt innen und Abstand zu allen Kanten ausreichend."""
    if len(polygon) < 3 or not _point_in_polygon(point, polygon):
        return False
    px, py = point
    for index, start in enumerate(polygon):
        end = polygon[(index + 1) % len(polygon)]
        if _distance_point_to_segment(px, py, start[0], start[1], end[0], end[1]) < radius:
            return False
    return True


def _shape_points(shape: str, x: float, y: float, size: float, angle_deg: float) -> list[tuple[float, float]]:
    return [
        _transform(local_x, local_y, x, y, size, size, angle_deg)
        for stroke in MARKER_SHAPES[shape]
        for local_x, local_y in stroke
    ]


def _text_points(text: str, x: float, y: float, height: float, angle_deg: float) -> list[tuple[float, float]]:
    width = height * 0.6
    step = width * 1.25
    angle_rad = math.radians(angle_deg)
    cursor_x, cursor_y = x, y
    points: list[tuple[float, float]] = []
    for character in text:
        if character == " ":
            cursor_x += step * math.cos(angle_rad)
            cursor_y += step * math.sin(angle_rad)
            continue
        character = character.upper()
        if character not in STROKE_FONT:
            raise ValueError(f"Zeichen nicht im Stroke-Font definiert: {character}")
        for stroke in STROKE_FONT[character]:
            for local_x, local_y in stroke:
                points.append(_transform(local_x, local_y, cursor_x, cursor_y, width, height, angle_deg))
        cursor_x += step * math.cos(angle_rad)
        cursor_y += step * math.sin(angle_rad)
    return points


def _transform(local_x: float, local_y: float, x: float, y: float, width: float, height: float, angle_deg: float) -> tuple[float, float]:
    scaled_x, scaled_y = local_x * width, local_y * height
    angle = math.radians(angle_deg)
    return (
        x + scaled_x * math.cos(angle) - scaled_y * math.sin(angle),
        y + scaled_x * math.sin(angle) + scaled_y * math.cos(angle),
    )


def _points_outside_reason(points: list[tuple[float, float]], x_min: float, x_max: float, y_min: float, y_max: float) -> str:
    for px, py in points:
        if not x_min <= px <= x_max:
            return f"Geometrie überschreitet X-Arbeitsraum ({px:.3f} mm)."
        if not y_min <= py <= y_max:
            return f"Geometrie überschreitet Y-Arbeitsraum ({py:.3f} mm)."
    return ""


def _circle_outside_reason(x: float, y: float, radius: float, x_min: float, x_max: float, y_min: float, y_max: float) -> str:
    if x - radius < x_min or x + radius > x_max:
        return "Kreisgeometrie überschreitet den X-Arbeitsraum."
    if y - radius < y_min or y + radius > y_max:
        return "Kreisgeometrie überschreitet den Y-Arbeitsraum."
    return ""


def _point_in_polygon(point: tuple[float, float], polygon: list[tuple[float, float]]) -> bool:
    x, y = point
    inside = False
    previous = polygon[-1]
    for current in polygon:
        x1, y1 = previous
        x2, y2 = current
        if (y1 > y) != (y2 > y):
            intersection_x = (x2 - x1) * (y - y1) / (y2 - y1) + x1
            if x <= intersection_x:
                inside = not inside
        previous = current
    return inside


def _distance_point_to_segment(px: float, py: float, x1: float, y1: float, x2: float, y2: float) -> float:
    dx, dy = x2 - x1, y2 - y1
    length_squared = dx * dx + dy * dy
    if length_squared <= 0.0:
        return math.hypot(px - x1, py - y1)
    factor = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / length_squared))
    return math.hypot(px - (x1 + factor * dx), py - (y1 + factor * dy))

"""Regressionstests für die dreistufige Markierbarkeitsprüfung."""

from __future__ import annotations

import unittest

from App.services.marking_geometry import (
    check_marking_geometry,
    marker_bounding_radius,
    polygon_contains_circle,
)


class MarkingGeometryTests(unittest.TestCase):
    def test_shape_fits_when_complete_symbol_is_inside(self) -> None:
        result = check_marking_geometry(
            x=50.0, y=50.0, shape="plus", marker_size=20.0, angle_deg=0.0,
            x_min=0.0, x_max=100.0, y_min=0.0, y_max=100.0,
        )
        self.assertTrue(result.shape_fits)

    def test_shape_fails_even_when_center_is_inside(self) -> None:
        result = check_marking_geometry(
            x=5.0, y=50.0, shape="plus", marker_size=20.0, angle_deg=0.0,
            x_min=0.0, x_max=100.0, y_min=0.0, y_max=100.0,
        )
        self.assertFalse(result.shape_fits)

    def test_text_can_fail_while_symbol_still_fits(self) -> None:
        result = check_marking_geometry(
            x=80.0, y=50.0, shape="plus", marker_size=10.0, angle_deg=0.0,
            x_min=0.0, x_max=100.0, y_min=0.0, y_max=100.0,
            text="LANGER TEXT", text_height=10.0,
        )
        self.assertTrue(result.shape_fits)
        self.assertFalse(result.text_fits)

    def test_circle_radius_is_included_in_symbol_check(self) -> None:
        result = check_marking_geometry(
            x=4.0, y=50.0, shape="circle_point", marker_size=10.0, angle_deg=0.0,
            x_min=0.0, x_max=100.0, y_min=0.0, y_max=100.0,
        )
        self.assertFalse(result.shape_fits)

    def test_coarse_live_check_uses_conservative_marker_radius(self) -> None:
        polygon = [(0.0, 0.0), (100.0, 0.0), (100.0, 100.0), (0.0, 100.0)]
        radius = marker_bounding_radius(shape="plus", marker_size=20.0)
        self.assertTrue(polygon_contains_circle((50.0, 50.0), polygon, radius))
        self.assertFalse(polygon_contains_circle((5.0, 50.0), polygon, radius))


if __name__ == "__main__":
    unittest.main()

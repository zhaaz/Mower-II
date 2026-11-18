"""Prüft die zufällige Punktwahl des temporären Untersuchungsdialogs."""

from __future__ import annotations

import random
import unittest

from App.dialogs.investigation_marking_dialog import generate_random_marking_points
from App.services.marking_geometry import check_marking_geometry


class InvestigationMarkingTests(unittest.TestCase):
    def test_generated_points_keep_complete_shape_inside_workspace(self) -> None:
        points = generate_random_marking_points(
            count=50,
            shape="cross",
            marker_size=80.0,
            angle_deg=27.0,
            x_min=0.0,
            x_max=500.0,
            y_min=0.0,
            y_max=450.0,
            rng=random.Random(42),
        )
        self.assertEqual(len(points), 50)
        for x, y in points:
            result = check_marking_geometry(
                x=x,
                y=y,
                shape="cross",
                marker_size=80.0,
                angle_deg=27.0,
                x_min=0.0,
                x_max=500.0,
                y_min=0.0,
                y_max=450.0,
            )
            self.assertTrue(result.shape_fits)

    def test_rejects_marker_larger_than_workspace(self) -> None:
        with self.assertRaises(ValueError):
            generate_random_marking_points(
                count=1,
                shape="square_point",
                marker_size=1000.0,
                angle_deg=0.0,
                x_min=0.0,
                x_max=500.0,
                y_min=0.0,
                y_max=450.0,
                rng=random.Random(1),
            )


if __name__ == "__main__":
    unittest.main()

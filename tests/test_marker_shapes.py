"""Prüft Markierungsformen, Vorschaugeometrie und Worker-Fehlerbehandlung."""

import unittest
from unittest.mock import Mock, call, patch

from App.dialogs.test_marking_dialog import build_preview_strokes
from App.stakeout_point import parse_point_line
from XYZ_Robot.marker_shapes import MARKER_CIRCLE_RADII, MARKER_SHAPES
from XYZ_Robot.xyz_robot import XYZRobot
from XYZ_Robot.xyz_robot_worker import XYZRobotWorker
from config.mower_config import CONFIG


class MarkerShapeTests(unittest.TestCase):
    def test_circle_point_center_is_a_single_dot(self) -> None:
        self.assertEqual(MARKER_SHAPES["circle_point"], [[(0.0, 0.0)]])
        self.assertEqual(MARKER_CIRCLE_RADII["circle_point"], (0.5,))

    def test_plus_double_circle_has_two_concentric_radii(self) -> None:
        self.assertEqual(MARKER_CIRCLE_RADII["plus_double_circle"], (0.30, 0.40))
        self.assertEqual(len(MARKER_SHAPES["plus_double_circle"]), 2)

    def test_open_plus_has_four_separated_arms_and_center_dot(self) -> None:
        shape = MARKER_SHAPES["plus_open_point"]

        self.assertEqual(len(shape), 5)
        self.assertEqual(shape[-1], [(0.0, 0.0)])
        for stroke in shape[:-1]:
            self.assertEqual(len(stroke), 2)
            self.assertTrue(all(abs(x) >= 0.08 or abs(y) >= 0.08 for x, y in stroke))

    def test_open_cross_has_four_separated_arms_and_center_dot(self) -> None:
        shape = MARKER_SHAPES["cross_open_point"]

        self.assertEqual(len(shape), 5)
        self.assertEqual(shape[-1], [(0.0, 0.0)])
        for stroke in shape[:-1]:
            self.assertEqual(len(stroke), 2)
            self.assertTrue(all(abs(x) >= 0.08 and abs(y) >= 0.08 for x, y in stroke))

    def test_square_is_closed_and_has_center_dot(self) -> None:
        shape = MARKER_SHAPES["square_point"]

        self.assertEqual(len(shape), 2)
        self.assertEqual(shape[0][0], shape[0][-1])
        self.assertEqual(shape[1], [(0.0, 0.0)])

    def test_single_point_stroke_uses_dot_without_polyline(self) -> None:
        robot = XYZRobot(port="TEST")
        robot.mark_dot_absolute = Mock()
        robot.mark_polyline_absolute = Mock()

        robot.mark_shape("circle_point", x=10.0, y=20.0, size=40.0)

        robot.mark_dot_absolute.assert_called_once_with(10.0, 20.0, travel_to_start=False)
        robot.mark_polyline_absolute.assert_not_called()

    def test_double_circle_executes_both_circle_paths(self) -> None:
        robot = XYZRobot(port="TEST")
        robot.z_to_travel = Mock()
        robot.move_xy_travel_absolute = Mock()
        robot.mark_shape = Mock()
        robot.move_circle_mark = Mock()

        robot.mark_point(
            x=100.0,
            y=200.0,
            size=40.0,
            shape="plus_double_circle",
        )

        self.assertEqual(
            robot.move_circle_mark.call_args_list,
            [
                call(x=100.0, y=200.0, radius=12.0),
                call(x=100.0, y=200.0, radius=16.0),
            ],
        )

    def test_mark_point_moves_directly_to_first_stroke_at_z_travel(self) -> None:
        robot = XYZRobot(port="TEST")
        robot.z_to_travel = Mock()
        robot.mark_shape = Mock()

        robot.mark_point(x=100.0, y=200.0, size=40.0, shape="plus")

        robot.z_to_travel.assert_called_once_with()
        robot.mark_shape.assert_called_once_with(
            shape_name="plus",
            x=100.0,
            y=200.0,
            size=40.0,
            angle_deg=0.0,
            first_stroke_at_travel=True,
        )

    def test_first_shape_stroke_moves_at_travel_height(self) -> None:
        robot = XYZRobot(port="TEST")
        events: list[object] = []
        robot.z_to_travel = Mock(side_effect=lambda: events.append("travel"))
        robot.z_to_clear = Mock(side_effect=lambda: events.append("clear"))
        robot.z_to_mark = Mock(side_effect=lambda: events.append("mark"))
        robot.move_xy_travel_absolute = Mock(
            side_effect=lambda **kwargs: events.append(("xy", kwargs["x"], kwargs["y"]))
        )
        robot.move_xy_mark_absolute = Mock()

        robot.mark_shape(
            "plus",
            x=100.0,
            y=200.0,
            size=40.0,
            first_stroke_at_travel=True,
        )

        self.assertEqual(events[:4], ["travel", ("xy", 80.0, 200.0), "clear", "mark"])

    def test_preview_uses_central_shape_and_circle_definitions(self) -> None:
        circle_point = build_preview_strokes(
            shape="circle_point",
            text="",
            marker_size=40.0,
            text_height=8.0,
            angle_deg=0.0,
        )
        double_circle = build_preview_strokes(
            shape="plus_double_circle",
            text="",
            marker_size=40.0,
            text_height=8.0,
            angle_deg=0.0,
        )

        self.assertEqual(circle_point[0], [(0.0, 0.0)])
        self.assertEqual(len(circle_point), 2)
        self.assertEqual(len(double_circle), 4)

    def test_standard_import_accepts_new_marker_codes(self) -> None:
        point_5 = parse_point_line('P5 1 2 3 5 "Doppelkreis"', 1)
        point_6 = parse_point_line('P6 1 2 3 6 "Mittelpunkt"', 2)
        point_7 = parse_point_line('P7 1 2 3 7 "Offenes X"', 3)
        point_8 = parse_point_line('P8 1 2 3 8 "Quadrat"', 4)

        self.assertEqual(point_5.marker_shape, "plus_double_circle")
        self.assertEqual(point_6.marker_shape, "plus_open_point")
        self.assertEqual(point_7.marker_shape, "cross_open_point")
        self.assertEqual(point_8.marker_shape, "square_point")

    def test_worker_moves_to_z_travel_after_marking(self) -> None:
        robot = Mock()
        robot.is_connected = True
        robot.get_current_position.return_value = {"X": 100.0, "Y": 200.0, "Z": 190.0}
        worker = XYZRobotWorker()
        worker.robot = robot

        with patch.object(CONFIG.xyz, "home_z_before_each_marking", False):
            worker._mark_point(
                x=100.0,
                y=200.0,
                marker_size=40.0,
                marker_shape="plus",
            )

        robot.mark_point.assert_called_once()
        robot.z_to_travel.assert_called_once_with()

    def test_worker_attempts_z_travel_after_marking_error(self) -> None:
        robot = Mock()
        robot.is_connected = True
        robot.mark_point.side_effect = RuntimeError("Testfehler")
        worker = XYZRobotWorker()
        worker.robot = robot

        with patch.object(CONFIG.xyz, "home_z_before_each_marking", False):
            with self.assertRaisesRegex(RuntimeError, "Testfehler"):
                worker._mark_point(
                    x=100.0,
                    y=200.0,
                    marker_size=40.0,
                    marker_shape="plus",
                )

        robot.z_to_travel.assert_called_once_with()


if __name__ == "__main__":
    unittest.main()

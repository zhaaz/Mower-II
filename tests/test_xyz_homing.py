"""Prüft Einzelachsen-Homing, Zustandsfreigaben und relative XYZ-Fahrten."""

import unittest
from unittest.mock import Mock

from XYZ_Robot.xyz_robot import XYZRobot
from XYZ_Robot.xyz_robot_state import XYZRobotState
from XYZ_Robot.xyz_robot_worker import XYZRobotWorker


class XYZHomingTests(unittest.TestCase):
    def test_state_is_fully_homed_only_after_all_axes(self) -> None:
        state = XYZRobotState(connected=True)

        state.set_axis_homed("X")
        state.set_axis_homed("Y")
        self.assertFalse(state.homed)
        self.assertTrue(state.homed_x)
        self.assertTrue(state.homed_y)
        self.assertFalse(state.homed_z)

        state.set_axis_homed("Z")
        self.assertTrue(state.homed)

        state.clear_homing()
        self.assertFalse(state.homed)
        self.assertFalse(state.homed_x)
        self.assertFalse(state.homed_y)
        self.assertFalse(state.homed_z)

    def test_robot_allows_motion_after_three_individual_homing_commands(self) -> None:
        robot = XYZRobot(port="TEST")
        robot.send_gcode = Mock(return_value=["ok"])

        robot.homing_x()
        robot.homing_y()
        self.assertFalse(robot._is_homed)

        robot.homing_z()
        self.assertTrue(robot._is_homed)
        self.assertEqual(robot._homed_axes, {"X", "Y", "Z"})

    def test_failed_axis_homing_does_not_mark_axis_as_homed(self) -> None:
        robot = XYZRobot(port="TEST")
        robot._homed_axes = {"X", "Y", "Z"}
        robot._is_homed = True
        robot.send_gcode = Mock(side_effect=TimeoutError("Test-Timeout"))

        with self.assertRaises(TimeoutError):
            robot.homing_x()

        self.assertFalse(robot._is_homed)
        self.assertEqual(robot._homed_axes, {"Y", "Z"})

    def test_individually_homed_axis_is_released_for_motion(self) -> None:
        robot = XYZRobot(port="TEST")
        robot.send_gcode = Mock(return_value=["ok"])
        robot._homed_axes = {"Z"}

        robot.move_absolute(z=190.0)

        with self.assertRaisesRegex(RuntimeError, "Homing fehlt für X"):
            robot.move_absolute(x=10.0)

    def test_zero_component_does_not_require_other_axis_homing(self) -> None:
        robot = XYZRobot(port="TEST")
        robot.send_gcode = Mock(return_value=["ok"])
        robot.get_current_position = Mock(return_value={"X": 10.0, "Y": 20.0, "Z": 190.0})
        robot._homed_axes = {"X"}

        robot.move_relative(dx=1.0, dy=0.0)

        with self.assertRaisesRegex(RuntimeError, "Homing fehlt für Y"):
            robot.move_relative(dx=0.0, dy=1.0)

    def test_worker_updates_axis_state_after_successful_homing(self) -> None:
        robot = Mock()
        robot.is_connected = True
        robot.get_current_position.return_value = {"X": 0.0, "Y": 0.0, "Z": 200.0}
        worker = XYZRobotWorker()
        worker.robot = robot
        worker.state.connected = True

        worker._home_axis("X")

        robot.homing_x.assert_called_once_with()
        self.assertTrue(worker.state.homed_x)
        self.assertFalse(worker.state.homed)

    def test_unknown_axis_is_rejected(self) -> None:
        state = XYZRobotState()
        with self.assertRaisesRegex(ValueError, "Unbekannte XYZ-Achse"):
            state.set_axis_homed("A")


if __name__ == "__main__":
    unittest.main()

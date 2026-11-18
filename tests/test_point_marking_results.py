"""Prüft Abschlussmeldungen und Messstatus des Punktmarkierungsdialogs."""

from __future__ import annotations

import unittest

from types import SimpleNamespace
from unittest.mock import Mock, call, patch

from App.dialogs.point_marking_dialog import (
    MarkingOutcome,
    PointMarkingDialog,
    format_marking_summary,
    measurement_status_text,
)
from config.mower_config import CONFIG


class PointMarkingResultTests(unittest.TestCase):
    def test_measurement_position_is_reached_in_safe_separate_steps(self) -> None:
        dialog = SimpleNamespace(
            _validated_marker_z_heights=lambda: (168.0, 172.0, 190.0),
            send_robot_command=Mock(),
            log=Mock(),
        )

        with (
            patch.object(CONFIG.xyz, "default_feedrate", 3000.0),
            patch.object(CONFIG.xyz, "feedrate_z", 900.0),
            patch.object(CONFIG.xyz, "tolerance_mm", 0.05),
        ):
            result = PointMarkingDialog.move_to_measurement_position(
                dialog,
                x=118.647,
                y=247.617,
                name="P_1",
            )

        self.assertEqual(result, 190.0)
        self.assertEqual(
            dialog.send_robot_command.call_args_list,
            [
                call(
                    "move_absolute_verified",
                    timeout_s=120.0,
                    z=190.0,
                    feedrate=900.0,
                    tolerance_mm=0.05,
                ),
                call(
                    "move_absolute_verified",
                    timeout_s=180.0,
                    x=118.647,
                    y=247.617,
                    feedrate=3000.0,
                    tolerance_mm=0.05,
                ),
            ],
        )

    def test_control_measurement_uses_trafo_stability_settle_time(self) -> None:
        measurement = SimpleNamespace(
            x=11.0,
            y=22.0,
            z=33.0,
            sample_count=3,
            window_duration_s=0.2,
            max_spread_mm=0.08,
        )
        receiver = Mock()
        receiver.capture_stable_point.return_value = measurement
        dialog = SimpleNamespace(
            tracker_receiver=receiver,
            _marker_to_reflector_lt_vector=lambda: (1.0, 2.0, 3.0),
            log=Mock(),
        )
        point = SimpleNamespace(x=10.0, y=20.0, z=30.0)

        with (
            patch.object(CONFIG.tracker, "capture_timeout_s", 10.0),
            patch.object(CONFIG.tracker, "capture_settle_time_s", 0.5),
        ):
            result = PointMarkingDialog._capture_mark_measurement(dialog, point)

        receiver.capture_stable_point.assert_called_once_with(
            timeout_s=10.0,
            min_age_after_start_s=0.5,
        )
        self.assertEqual(result["reflector_lt"], (11.0, 22.0, 33.0))

    def test_measurement_status_is_separate_from_marking_status(self) -> None:
        self.assertEqual(
            measurement_status_text(SimpleNamespace(marked=True)),
            "nicht gemessen",
        )
        self.assertEqual(
            measurement_status_text(
                SimpleNamespace(
                    marked=True,
                    measured_after_marking=True,
                    measurement_valid=True,
                )
            ),
            "gemessen",
        )
        self.assertEqual(
            measurement_status_text(
                SimpleNamespace(
                    marked=True,
                    measured_after_marking=True,
                    measurement_valid=False,
                )
            ),
            "gemessen (prüfen)",
        )
        self.assertEqual(
            measurement_status_text(
                SimpleNamespace(marked=True, marking_state="marked_measurement_failed")
            ),
            "Messung fehlgeschlagen",
        )

    def test_summary_groups_successfully_measured_points(self) -> None:
        summary = format_marking_summary(
            [
                MarkingOutcome("P1", "P1: abgesteckt und gemessen", "measured"),
                MarkingOutcome("P2", "P2: abgesteckt und gemessen", "measured"),
            ]
        )

        self.assertEqual(summary, "Punkte P1, P2 wurden abgesteckt und gemessen.")

    def test_summary_uses_singular_for_one_measured_point(self) -> None:
        summary = format_marking_summary(
            [MarkingOutcome("P1", "P1: abgesteckt und gemessen", "measured")]
        )

        self.assertEqual(summary, "Punkt P1 wurde abgesteckt und gemessen.")

    def test_summary_keeps_individual_mixed_results(self) -> None:
        summary = format_marking_summary(
            [
                MarkingOutcome("P1", "P1: abgesteckt und gemessen", "measured"),
                MarkingOutcome(
                    "P2",
                    "P2: abgesteckt, Messung nicht möglich",
                    "measurement_failed",
                ),
            ]
        )

        self.assertEqual(
            summary,
            "P1: abgesteckt und gemessen\nP2: abgesteckt, Messung nicht möglich",
        )


if __name__ == "__main__":
    unittest.main()

"""Prüft Konfigurationsmigration, Reload und gezielte Default-Updates."""

from __future__ import annotations

import copy
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import config.mower_config as mower_config


class ConfigReloadTests(unittest.TestCase):
    def setUp(self) -> None:
        self.active_config = mower_config.CONFIG
        self.backup = copy.deepcopy(self.active_config)

    def tearDown(self) -> None:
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
            setattr(
                self.active_config,
                section_name,
                copy.deepcopy(getattr(self.backup, section_name)),
            )

    def test_reload_updates_existing_config_object(self) -> None:
        refreshed = copy.deepcopy(self.active_config)
        refreshed.xyz.port = "COM77"
        refreshed.arn.kp = 7.5
        refreshed.marker.size_mm = 123.0

        with patch.object(mower_config, "load_config", return_value=refreshed):
            result = mower_config.reload_active_config()

        self.assertIs(result, self.active_config)
        self.assertEqual(self.active_config.xyz.port, "COM77")
        self.assertEqual(self.active_config.arn.kp, 7.5)
        self.assertEqual(self.active_config.marker.size_mm, 123.0)

    def test_runtime_directories_match_current_data_layout(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            data_dir = Path(directory) / "data"
            with patch.object(mower_config, "DATA_DIR", data_dir):
                mower_config.ensure_runtime_directories()

            expected = (
                "config",
                "tracker",
                "punktdateien",
                "export",
                "kalibrierung/marker_offset",
                "kalibrierung/historie",
                "projekte/autosave",
                "logs",
            )
            for relative in expected:
                self.assertTrue((data_dir / relative).is_dir(), relative)

            self.assertFalse((data_dir / "messungen").exists())

    def test_packaged_config_has_priority_for_first_start(self) -> None:
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            data_dir = root / "data"
            config_path = data_dir / "config" / "mower_config.json"
            packaged_config = root / "packaged.json"
            template_config = root / "template.json"
            packaged_config.write_text('{"source": "packaged"}', encoding="utf-8")
            template_config.write_text('{"source": "template"}', encoding="utf-8")

            with (
                patch.object(mower_config, "DATA_DIR", data_dir),
                patch.object(mower_config, "CONFIG_PATH", config_path),
                patch.object(mower_config, "PACKAGED_CONFIG_PATH", packaged_config),
                patch.object(mower_config, "CONFIG_TEMPLATE_PATH", template_config),
            ):
                mower_config._prepare_external_config()

            self.assertEqual(
                config_path.read_text(encoding="utf-8"),
                '{"source": "packaged"}',
            )

    def test_reload_error_keeps_previous_config(self) -> None:
        previous_port = self.active_config.xyz.port

        with patch.object(
            mower_config,
            "load_config",
            side_effect=ValueError("ungültige Test-Config"),
        ):
            with self.assertRaisesRegex(ValueError, "ungültige Test-Config"):
                mower_config.reload_active_config()

        self.assertEqual(self.active_config.xyz.port, previous_port)

    def test_marker_label_mode_is_validated(self) -> None:
        candidate = copy.deepcopy(self.active_config)
        candidate.marker.label_mode = "Unbekannt"

        with self.assertRaisesRegex(
            mower_config.ConfigValidationError,
            "marker.label_mode",
        ):
            mower_config.validate_config(candidate)

    def test_global_tracker_capture_timeout_must_be_positive(self) -> None:
        candidate = copy.deepcopy(self.active_config)
        candidate.tracker.capture_timeout_s = 0.0

        with self.assertRaisesRegex(
            mower_config.ConfigValidationError,
            "tracker.capture_timeout_s",
        ):
            mower_config.validate_config(candidate)

    def test_z_feedrate_must_be_positive(self) -> None:
        candidate = copy.deepcopy(self.active_config)
        candidate.xyz.feedrate_z = 0.0

        with self.assertRaisesRegex(
            mower_config.ConfigValidationError,
            "xyz.feedrate_z",
        ):
            mower_config.validate_config(candidate)

    def test_tracker_stability_window_is_validated(self) -> None:
        candidate = copy.deepcopy(self.active_config)
        candidate.tracker.stable_required_count = 1

        with self.assertRaisesRegex(
            mower_config.ConfigValidationError,
            "tracker.stable_required_count",
        ):
            mower_config.validate_config(candidate)

    def test_tracker_zero_minimum_duration_is_valid(self) -> None:
        candidate = copy.deepcopy(self.active_config)
        candidate.tracker.stable_min_duration_s = 0.0
        candidate.tracker.capture_settle_time_s = 0.0

        mower_config.validate_config(candidate)

    def test_marker_defaults_are_saved_and_applied_in_place(self) -> None:
        candidate = copy.deepcopy(self.active_config)

        with (
            patch.object(mower_config, "load_config", return_value=candidate),
            patch.object(mower_config, "save_config") as save_config,
        ):
            mower_config.update_marker_defaults(
                shape="plus_double_circle",
                size_mm=55.0,
                text_height_mm=9.5,
            )

        self.assertEqual(candidate.marker.shape, "plus_double_circle")
        self.assertEqual(candidate.marker.size_mm, 55.0)
        self.assertEqual(candidate.marker.text_height_mm, 9.5)
        self.assertEqual(self.active_config.marker.shape, "plus_double_circle")
        self.assertEqual(self.active_config.marker.size_mm, 55.0)
        self.assertEqual(self.active_config.marker.text_height_mm, 9.5)
        save_config.assert_called_once_with(candidate)


if __name__ == "__main__":
    unittest.main()

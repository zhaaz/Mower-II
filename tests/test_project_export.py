"""Prüft Standardexport, Full Export und relevante Projektdateifelder."""

import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace

from App.services.project_file import export_points_txt, export_project_txt
from App.stakeout_point import load_points_from_txt


class ProjectExportTests(unittest.TestCase):
    def _target(self, name: str) -> Path:
        directory = tempfile.TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        return Path(directory.name) / name

    def test_standard_export_can_be_imported_again(self) -> None:
        target = self._target("export.txt")
        point = SimpleNamespace(
            name="P_1",
            x=1974.158015,
            y=-1189.685819,
            z=-1300.659017,
            marker_code=2,
            remark="Text mit Leerzeichen",
        )

        export_points_txt(path=target, points=[point], project_path="projekt.mower.json")
        imported = load_points_from_txt(target)

        self.assertEqual(len(imported), 1)
        self.assertEqual(imported[0].name, point.name)
        self.assertEqual(imported[0].x, point.x)
        self.assertEqual(imported[0].y, point.y)
        self.assertEqual(imported[0].z, point.z)
        self.assertEqual(imported[0].marker_code, point.marker_code)
        self.assertEqual(imported[0].remark, point.remark)

    def test_full_export_contains_measurement_results(self) -> None:
        target = self._target("full_export.txt")
        point = SimpleNamespace(
            name="P_2",
            x=100.0,
            y=200.0,
            z=300.0,
            marker_code=1,
            remark="A2",
            marked=True,
            measured_after_marking=True,
            marking_state="marked",
            measured_at="2026-11-04T15:30:00",
            measured_marker_lt_x=100.1,
            measured_marker_lt_y=199.8,
            measured_marker_lt_z=300.3,
            measurement_dx=0.1,
            measurement_dy=-0.2,
            measurement_dz=0.3,
            measurement_d2d=0.223607,
            measurement_d3d=0.374166,
            measurement_valid=True,
            measurement_attempts=1,
            measurement_warning="",
        )

        export_project_txt(path=target, points=[point], project_path="projekt.mower.json")
        content = target.read_text(encoding="utf-8")

        self.assertIn("Punkt-ID;X;Y;Z;Markierungsart;Markierungstext;Status", content)
        self.assertIn('P_2;100.000000;200.000000;300.000000;1;"A2";markiert und gemessen', content)
        self.assertIn("2026-11-04T15:30:00;100.100000;199.800000;300.300000", content)
        self.assertIn(";ja;1;", content)

    def test_full_export_reports_failed_measurement(self) -> None:
        target = self._target("failed.txt")
        point = SimpleNamespace(
            name="P_3",
            x=1.0,
            y=2.0,
            z=3.0,
            marker_code=1,
            remark="",
            marked=True,
            measured_after_marking=False,
            marking_state="marked_measurement_failed",
            measurement_valid=False,
            measurement_warning="Tracker nicht messbereit",
        )

        export_project_txt(path=target, points=[point])
        content = target.read_text(encoding="utf-8")

        self.assertIn("markiert, Messung fehlgeschlagen", content)
        self.assertIn(";nein;;Tracker nicht messbereit", content)


if __name__ == "__main__":
    unittest.main()

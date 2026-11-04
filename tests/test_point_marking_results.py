from __future__ import annotations

import unittest

from App.dialogs.point_marking_dialog import MarkingOutcome, format_marking_summary


class PointMarkingResultTests(unittest.TestCase):
    def test_summary_contains_each_point_result(self) -> None:
        summary = format_marking_summary(
            [
                MarkingOutcome("P1", "P1: markiert und gemessen"),
                MarkingOutcome("P2", "P2: markiert, Messung nicht möglich"),
            ]
        )

        self.assertIn("Absteckung abgeschlossen", summary)
        self.assertIn("P1: markiert und gemessen", summary)
        self.assertIn("P2: markiert, Messung nicht möglich", summary)


if __name__ == "__main__":
    unittest.main()

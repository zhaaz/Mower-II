"""Prüft Tracker-UDP-Parser, Rohdatenbeobachter und Stable-Point-Aufnahme."""

import unittest
from datetime import datetime

from App.dialogs.tracker_udp_test_dialog import decode_raw_payload, format_datagram
from Lasertracker.lasertracker_receiver import LasertrackerReceiver
from Lasertracker.lasertracker_state import LasertrackerState, TrackerMeasurement


class TrackerUdpTests(unittest.TestCase):
    def test_default_window_accepts_three_close_values(self) -> None:
        state = LasertrackerState()

        for timestamp, x in ((0.0, 1.00), (0.1, 1.04), (0.2, 1.08)):
            state.update_measurement(
                TrackerMeasurement(timestamp=timestamp, x=x, y=2.0, z=3.0)
            )

        self.assertTrue(state.stable)

    def test_stable_window_is_averaged(self) -> None:
        points = [
            TrackerMeasurement(timestamp=1.0, x=1.00, y=2.00, z=3.00),
            TrackerMeasurement(timestamp=1.1, x=1.03, y=2.03, z=3.03),
            TrackerMeasurement(timestamp=1.2, x=1.06, y=2.06, z=3.06),
        ]

        measurement = LasertrackerReceiver.average_measurements(points)

        self.assertAlmostEqual(measurement.x, 1.03)
        self.assertAlmostEqual(measurement.y, 2.03)
        self.assertAlmostEqual(measurement.z, 3.03)
        self.assertEqual(measurement.sample_count, 3)
        self.assertAlmostEqual(measurement.window_duration_s, 0.2)
        self.assertGreater(measurement.max_spread_mm, 0.0)

    def test_stability_requires_count_and_minimum_duration(self) -> None:
        state = LasertrackerState(
            stable_threshold_mm=0.1,
            stable_required_count=5,
            stable_min_duration_s=1.0,
        )

        for timestamp in (0.0, 0.2, 0.4, 0.6, 0.8):
            state.update_measurement(
                TrackerMeasurement(timestamp=timestamp, x=1.0, y=2.0, z=3.0)
            )
        self.assertFalse(state.stable)

        state.update_measurement(
            TrackerMeasurement(timestamp=1.0, x=1.0, y=2.0, z=3.0)
        )
        self.assertTrue(state.stable)

    def test_slow_drift_is_not_stable(self) -> None:
        state = LasertrackerState(
            stable_threshold_mm=0.1,
            stable_required_count=5,
            stable_min_duration_s=1.0,
        )

        for index, timestamp in enumerate((0.0, 0.25, 0.5, 0.75, 1.0)):
            state.update_measurement(
                TrackerMeasurement(
                    timestamp=timestamp,
                    x=index * 0.03,
                    y=0.0,
                    z=0.0,
                )
            )

        self.assertFalse(state.stable)

    def test_parser_accepts_pipe_watch_format(self) -> None:
        raw = (
            "A::0 - Leica emScon AT403| X, 1851.92, | Y, -1287.62, | "
            "Z, -1004.62, | Last, Main::P_3, | , Units: (mm) , |"
        )

        measurement = LasertrackerReceiver.parse_sa_watch_line(raw)

        self.assertIsNotNone(measurement)
        self.assertEqual(measurement.x, 1851.92)
        self.assertEqual(measurement.y, -1287.62)
        self.assertEqual(measurement.z, -1004.62)
        self.assertEqual(measurement.unit, "mm")
        self.assertEqual(measurement.raw, raw)

    def test_parser_accepts_compact_scientific_csv_format(self) -> None:
        raw = "X,1.8519203692779345e+003,Y,-1.2876168195654695e+003,Z,-1.0046170039042796e+003"

        measurement = LasertrackerReceiver.parse_sa_watch_line(raw)

        self.assertIsNotNone(measurement)
        self.assertAlmostEqual(measurement.x, 1851.9203692779345)
        self.assertAlmostEqual(measurement.y, -1287.6168195654695)
        self.assertAlmostEqual(measurement.z, -1004.6170039042796)
        self.assertEqual(measurement.unit, "unknown")

    def test_parser_rejects_incomplete_or_nonfinite_coordinates(self) -> None:
        self.assertIsNone(LasertrackerReceiver.parse_sa_watch_line("X,1.0,Y,2.0"))
        self.assertIsNone(
            LasertrackerReceiver.parse_sa_watch_line("X,1.0,Y,2.0,Z,1e999")
        )

    def test_raw_listener_receives_unmodified_datagram(self) -> None:
        receiver = LasertrackerReceiver()
        received = []

        def listener(data: bytes, addr: tuple[str, int]) -> None:
            received.append((data, addr))

        receiver.add_raw_datagram_listener(listener)
        receiver.add_raw_datagram_listener(listener)
        receiver._notify_raw_datagram(b"X|Y|Z\r\n", ("192.168.1.20", 50123))

        self.assertEqual(received, [(b"X|Y|Z\r\n", ("192.168.1.20", 50123))])

        receiver.remove_raw_datagram_listener(listener)
        receiver._notify_raw_datagram(b"zweites Paket", ("192.168.1.20", 50123))
        self.assertEqual(len(received), 1)

    def test_payload_decoder_falls_back_to_latin_1(self) -> None:
        self.assertEqual(decode_raw_payload(b"Gr\xfc\xdfe"), "Grüße")

    def test_datagram_format_contains_source_size_and_payload(self) -> None:
        text = format_datagram(
            datetime(2026, 11, 4, 16, 17, 18, 123000),
            b"raw data",
            ("10.0.0.5", 12345),
        )

        self.assertIn("[16:17:18.123] 10.0.0.5:12345 | 8 Bytes", text)
        self.assertIn("raw data", text)


if __name__ == "__main__":
    unittest.main()

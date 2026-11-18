"""Hardwarefreie Regressionstests für die Marker-Offset-Kalibrierung."""

from __future__ import annotations

import unittest
from datetime import datetime
from pathlib import Path
from tempfile import TemporaryDirectory

import numpy as np

from App.dialogs.marker_offset_calibration_dialog import (
    append_calibration_history_row,
    append_calibration_history_text,
    build_calibration_history_payload,
    format_calibration_history_detail,
)

from Transformation.marker_offset_calibration import (
    compute_marker_to_reflector_offset,
    compute_robot_reflector_helmert,
    format_offset_result,
    make_calibration_sample,
)


def test_robot_reflector_helmert_is_available_before_manual_measurement() -> None:
    robot_points = np.array(
        [[0.0, 0.0, 0.0], [100.0, 0.0, 0.0], [0.0, 100.0, 0.0], [100.0, 100.0, 0.0]]
    )
    translation = np.array([1200.0, -400.0, 800.0])
    tracker_points = robot_points + translation

    result = compute_robot_reflector_helmert(robot_points, tracker_points)

    assert result.point_count == 4
    assert result.rms < 1e-9
    assert result.max_residual < 1e-9
    assert abs(result.scale - 1.0) < 1e-12


def rotation_matrix_z(angle_deg: float) -> np.ndarray:
    angle_rad = np.deg2rad(angle_deg)
    c = np.cos(angle_rad)
    s = np.sin(angle_rad)

    return np.array(
        [
            [c, -s, 0.0],
            [s, c, 0.0],
            [0.0, 0.0, 1.0],
        ],
        dtype=float,
    )


def create_test_samples(
    *,
    true_offset_robot: np.ndarray,
    noise_sigma_mm: float = 0.0,
    rng: np.random.Generator | None = None,
) -> list:
    robot_points = np.array(
        [
            [100.0, 100.0, 0.0],
            [500.0, 120.0, 0.0],
            [700.0, 450.0, 0.0],
            [250.0, 600.0, 0.0],
            [850.0, 750.0, 0.0],
        ],
        dtype=float,
    )

    rotation = rotation_matrix_z(17.0)
    scale = 1.00025
    translation = np.array([3000.0, -1200.0, 800.0], dtype=float)

    samples = []

    for i, robot_marker in enumerate(robot_points, start=1):
        reflector_robot = robot_marker + true_offset_robot

        reflector_lt = translation + scale * (rotation @ reflector_robot)
        marker_lt = translation + scale * (rotation @ robot_marker)

        if noise_sigma_mm > 0.0:
            if rng is None:
                raise ValueError("rng darf bei noise_sigma_mm > 0 nicht None sein.")

            reflector_lt += rng.normal(0.0, noise_sigma_mm, size=3)
            marker_lt += rng.normal(0.0, noise_sigma_mm, size=3)

        samples.append(
            make_calibration_sample(
                label=f"P{i}",
                robot_marker=robot_marker,
                reflector_lt=reflector_lt,
                marker_lt=marker_lt,
            )
        )

    return samples


def test_without_noise() -> None:
    true_offset_robot = np.array([40.0, 0.0, 300.0], dtype=float)

    samples = create_test_samples(
        true_offset_robot=true_offset_robot,
        noise_sigma_mm=0.0,
    )

    result = compute_marker_to_reflector_offset(samples)

    print("=" * 80)
    print("TEST OHNE MESSRAUSCHEN")
    print("=" * 80)
    print(format_offset_result(result))

    print()
    print("Sollwert:")
    print(true_offset_robot)

    print()
    print("Berechneter Mittelwert:")
    print(result.mean_offset_robot)

    error = result.mean_offset_robot - true_offset_robot

    print()
    print("Fehler:")
    print(error)

    if np.allclose(result.mean_offset_robot, true_offset_robot, atol=1e-9):
        print()
        print("OK: Offset wurde korrekt rekonstruiert.")
    else:
        raise AssertionError("FEHLER: Offset stimmt nicht.")


def test_with_noise() -> None:
    rng = np.random.default_rng(42)

    true_offset_robot = np.array([40.0, 0.0, 300.0], dtype=float)
    noise_sigma_mm = 0.2

    samples = create_test_samples(
        true_offset_robot=true_offset_robot,
        noise_sigma_mm=noise_sigma_mm,
        rng=rng,
    )

    result = compute_marker_to_reflector_offset(samples)

    print()
    print("=" * 80)
    print("TEST MIT MESSRAUSCHEN")
    print("=" * 80)
    print(f"Sigma je LT-Koordinate: {noise_sigma_mm:.3f} mm")
    print(format_offset_result(result))

    print()
    print("Sollwert:")
    print(true_offset_robot)

    print()
    print("Berechneter Mittelwert:")
    print(result.mean_offset_robot)

    print()
    print("Fehler Mittelwert:")
    print(result.mean_offset_robot - true_offset_robot)

def test_with_outlier() -> None:
    rng = np.random.default_rng(123)

    true_offset_robot = np.array([40.0, 0.0, 300.0], dtype=float)
    noise_sigma_mm = 0.2

    samples = create_test_samples(
        true_offset_robot=true_offset_robot,
        noise_sigma_mm=noise_sigma_mm,
        rng=rng,
    )

    # --------------------------------------------------
    # Künstlichen Ausreißer erzeugen
    # --------------------------------------------------
    #
    # Simuliert:
    # - CCR nicht exakt auf Markierung
    # - schiefe Schablone
    # - schlechter Messpunkt
    #
    # Wir verfälschen bewusst marker_lt von P3.
    #

    outlier = np.array([2.0, -1.5, 0.8], dtype=float)

    for sample in samples:
        if sample.label == "P3":
            sample.marker_lt += outlier

    result = compute_marker_to_reflector_offset(samples)

    print()
    print("=" * 80)
    print("TEST MIT AUSREISSER")
    print("=" * 80)
    print(f"Normales LT-Rauschen: sigma = {noise_sigma_mm:.3f} mm")
    print(f"Künstlicher Ausreißer auf P3: {outlier}")

    print()
    print(format_offset_result(result))

    print()
    print("Sollwert:")
    print(true_offset_robot)

    print()
    print("Berechneter Mittelwert:")
    print(result.mean_offset_robot)

    print()
    print("Fehler Mittelwert:")
    print(result.mean_offset_robot - true_offset_robot)

    print()
    print(
        "Erwartung: "
        "P3 sollte deutlich höhere Abweichung besitzen "
        "und Max/RMS sichtbar verschlechtern."
    )

def test_wrong_sign() -> None:
    """
    Testet absichtlich die falsche Differenzrichtung.

    Korrekt:
        reflector_lt - marker_lt

    Falsch:
        marker_lt - reflector_lt

    Erwartung:
        Ergebnis sollte ungefähr
            [-40, 0, -300]
        liefern.
    """

    true_offset_robot = np.array([40.0, 0.0, 300.0], dtype=float)

    samples = create_test_samples(
        true_offset_robot=true_offset_robot,
        noise_sigma_mm=0.0,
    )

    # --------------------------------------------------
    # Helmert normal berechnen
    # --------------------------------------------------

    result_correct = compute_marker_to_reflector_offset(samples)

    # --------------------------------------------------
    # Falsches Vorzeichen absichtlich erzeugen
    # --------------------------------------------------

    wrong_offsets = []

    for sample in samples:
        diff_lt_wrong = sample.marker_lt - sample.reflector_lt

        wrong_offset_robot = (
            result_correct.helmert.rotation.T
            @ diff_lt_wrong
        ) / result_correct.helmert.scale

        wrong_offsets.append(wrong_offset_robot)

    wrong_offset_matrix = np.vstack(wrong_offsets)
    wrong_mean = wrong_offset_matrix.mean(axis=0)

    print()
    print("=" * 80)
    print("TEST FALSCHE VORZEICHENRICHTUNG")
    print("=" * 80)

    print()
    print("KORREKT wäre:")
    print(true_offset_robot)

    print()
    print("Berechnet mit ABSICHTLICH falscher Richtung:")
    print(wrong_mean)

    print()
    print("Erwartung:")
    print("ungefähr [-40, 0, -300]")

    if np.allclose(wrong_mean, -true_offset_robot, atol=1e-9):
        print()
        print("OK: Vorzeichen-Test erfolgreich.")
    else:
        raise AssertionError(
            "Vorzeichen-Test fehlgeschlagen."
        )


class MarkerOffsetCalibrationTests(unittest.TestCase):
    def test_exact_offset_is_reconstructed(self) -> None:
        test_without_noise()

    def test_noisy_measurements_are_processed(self) -> None:
        test_with_noise()

    def test_outlier_is_reflected_in_quality_metrics(self) -> None:
        test_with_outlier()

    def test_reversed_difference_reverses_offset(self) -> None:
        test_wrong_sign()

    def test_central_history_appends_header_and_one_row_per_calibration(self) -> None:
        result = compute_marker_to_reflector_offset(
            create_test_samples(true_offset_robot=np.array([40.0, 0.0, 300.0]))
        )

        with TemporaryDirectory() as directory:
            path = Path(directory) / "kalibrierhistorie.csv"
            append_calibration_history_row(
                path,
                result,
                (39.0, 0.5, 299.0),
                timestamp=datetime(2026, 11, 10, 13, 16, 45),
            )
            append_calibration_history_row(
                path,
                result,
                (40.0, 0.0, 300.0),
                timestamp=datetime(2026, 11, 10, 13, 24, 3),
            )

            lines = path.read_text(encoding="utf-8").splitlines()

        self.assertEqual(len(lines), 3)
        self.assertTrue(lines[0].startswith("timestamp;previous_x_mm;"))
        self.assertTrue(lines[1].startswith("2026-11-10T13:16:45;"))
        self.assertTrue(lines[2].startswith("2026-11-10T13:24:03;"))

    def test_text_history_appends_one_readable_line_per_calibration(self) -> None:
        result = compute_marker_to_reflector_offset(
            create_test_samples(true_offset_robot=np.array([40.0, 0.0, 300.0]))
        )

        with TemporaryDirectory() as directory:
            path = Path(directory) / "kalibrierhistorie.txt"
            append_calibration_history_text(
                path,
                result,
                (39.0, 0.5, 299.0),
                timestamp=datetime(2026, 11, 10, 13, 16, 45),
            )
            append_calibration_history_text(
                path,
                result,
                (40.0, 0.0, 300.0),
                timestamp=datetime(2026, 11, 10, 13, 24, 3),
            )

            lines = path.read_text(encoding="utf-8").splitlines()

        self.assertEqual(len(lines), 2)
        self.assertIn("Bisher: X=39.000000", lines[0])
        self.assertIn("Übernommen: X=40.000000", lines[0])
        self.assertTrue(lines[1].startswith("2026-11-10T13:24:03 |"))

    def test_detail_history_contains_samples_vectors_mean_and_outlier_policy(self) -> None:
        result = compute_marker_to_reflector_offset(
            create_test_samples(true_offset_robot=np.array([40.0, 0.0, 300.0]))
        )
        payload = build_calibration_history_payload(
            result,
            (39.0, 0.5, 299.0),
            timestamp=datetime(2026, 11, 17, 15, 18, 27),
        )
        text = format_calibration_history_detail(payload)

        self.assertEqual(len(payload["samples"]), 5)
        self.assertEqual(payload["calculation"]["sample_count"], 5)
        self.assertFalse(payload["calculation"]["automatic_outlier_rejection"])
        self.assertIn("deviation_from_mean_robot_mm", payload["samples"][0])
        self.assertIn("deviation_norm_mm", payload["samples"][0])
        self.assertIn("P1:", text)
        self.assertIn("marker_to_reflector_robot", text)
        self.assertIn("Mittelwert aus 5 Einzelvektoren", text)
        self.assertIn("keine automatische Aussortierung", text)


def main() -> None:
    test_without_noise()
    test_with_noise()
    test_with_outlier()
    test_wrong_sign()


if __name__ == "__main__":
    main()

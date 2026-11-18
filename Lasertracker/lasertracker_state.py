"""Definiert einzelne Trackermessungen und den aktuellen UDP-Empfangszustand."""

# lasertracker_state.py

from dataclasses import dataclass, field
from collections import deque
import math


@dataclass
class TrackerMeasurement:
    timestamp: float
    x: float
    y: float
    z: float
    unit: str = "unknown"
    raw: str = ""
    sample_count: int = 1
    window_duration_s: float = 0.0
    max_spread_mm: float = 0.0


@dataclass
class LasertrackerState:
    receiving: bool = False
    data_valid: bool = False
    stale: bool = True
    stable: bool = False

    x: float | None = None
    y: float | None = None
    z: float | None = None
    unit: str = "unknown"

    last_measurement_timestamp: float | None = None
    data_age_seconds: float | None = None
    measurement_count: int = 0

    stale_threshold_seconds: float = 3.0
    stable_threshold_mm: float = 0.1
    stable_required_count: int = 3
    stable_min_duration_s: float = 0.0

    recent_measurements: deque[TrackerMeasurement] = field(
        default_factory=lambda: deque(maxlen=200)
    )

    def update_measurement(self, measurement: TrackerMeasurement) -> None:
        self.receiving = True
        self.data_valid = True
        self.stale = False

        self.x = measurement.x
        self.y = measurement.y
        self.z = measurement.z
        self.unit = measurement.unit

        self.last_measurement_timestamp = measurement.timestamp
        self.data_age_seconds = 0.0
        self.measurement_count += 1

        self.recent_measurements.append(measurement)
        self.stable = self._calculate_stable()

    def update_age(self, now_timestamp: float) -> None:
        if self.last_measurement_timestamp is None:
            self.data_age_seconds = None
            self.stale = True
            self.stable = False
            return

        self.data_age_seconds = now_timestamp - self.last_measurement_timestamp
        self.stale = self.data_age_seconds > self.stale_threshold_seconds

        if self.stale:
            self.receiving = False
            self.stable = False

    def _calculate_stable(self) -> bool:
        points = self.stability_window()
        return bool(points) and self.points_are_stable(points)

    def stability_window(
            self,
            points: list[TrackerMeasurement] | None = None,
    ) -> list[TrackerMeasurement]:
        """Returns a recent window spanning the configured minimum duration."""
        history = list(self.recent_measurements) if points is None else list(points)
        if len(history) < self.stable_required_count:
            return []

        minimum_duration = max(float(self.stable_min_duration_s), 0.0)
        if minimum_duration <= 0.0:
            return history[-self.stable_required_count:]

        latest_timestamp = history[-1].timestamp
        if latest_timestamp - history[0].timestamp < minimum_duration:
            return []

        cutoff = latest_timestamp - minimum_duration
        start_index = 0
        for index, measurement in enumerate(history):
            if measurement.timestamp >= cutoff:
                start_index = max(0, index - 1)
                break

        window = history[start_index:]
        if len(window) < self.stable_required_count:
            return []
        if window[-1].timestamp - window[0].timestamp < minimum_duration:
            return []
        return window

    def points_are_stable(self, points: list[TrackerMeasurement]) -> bool:
        if len(points) < self.stable_required_count:
            return False

        return self.max_pairwise_distance(points) <= self.stable_threshold_mm

    @staticmethod
    def max_pairwise_distance(points: list[TrackerMeasurement]) -> float:
        maximum = 0.0

        for index, first in enumerate(points):
            for second in points[index + 1:]:
                distance = math.sqrt(
                    (first.x - second.x) ** 2
                    + (first.y - second.y) ** 2
                    + (first.z - second.z) ** 2
                )
                maximum = max(maximum, distance)
        return maximum

    def clear(self) -> None:
        self.receiving = False
        self.data_valid = False
        self.stale = True
        self.stable = False

        self.x = None
        self.y = None
        self.z = None
        self.unit = "unknown"

        self.last_measurement_timestamp = None
        self.data_age_seconds = None
        self.measurement_count = 0
        self.recent_measurements.clear()

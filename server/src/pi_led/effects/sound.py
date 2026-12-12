"""What the sound-reactive effects share: smoothing levels over time and scaling them to the music."""

import math

import numpy as np
from numpy.typing import NDArray

from pi_led.audio import BAND_COUNT

QUIET_PEAK = 0.25
"""The lowest peak a band is scaled to, so a silent room's hiss is boosted at most four times."""

PEAK_MEMORY_SECONDS = 10.0
"""How long a band's loudest moment keeps setting its scale. After a loud song a quieter one takes
about this long to fill the strip again."""


def approach(
    current: NDArray[np.float64],
    target: NDArray[np.float64],
    rise_seconds: float,
    fall_seconds: float,
    elapsed_seconds: float,
) -> NDArray[np.float64]:
    """Move each value exponentially towards its target. Each time constant is how long a value takes
    to cover about two thirds of the gap, rising or falling."""
    seconds = np.where(target > current, rise_seconds, fall_seconds)
    return current + (target - current) * (1 - np.exp(-elapsed_seconds / seconds))


class Loudness:
    """Each band's level as a share of its own recent peak, so quiet songs and soft treble still show."""

    def __init__(self) -> None:
        self._peaks = np.full(BAND_COUNT, QUIET_PEAK)

    def scale(self, levels: NDArray[np.float64], elapsed_seconds: float) -> NDArray[np.float64]:
        remembered = self._peaks * math.exp(-elapsed_seconds / PEAK_MEMORY_SECONDS)
        self._peaks = np.maximum(np.maximum(levels, QUIET_PEAK), remembered)
        return levels / self._peaks


def distance_from_center(led_count: int) -> NDArray[np.float64]:
    """Each LED's distance from the middle of the strip: 0 in the middle, nearly 1 at either end."""
    return np.abs(np.arange(led_count) - (led_count - 1) / 2) / (led_count / 2)

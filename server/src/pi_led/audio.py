"""Sound levels streamed from a browser's microphone, for the audio-reactive effects.

The web remote analyses its own microphone (any phone or computer can be the listener) and sends
the loudness of each frequency band many times a second. The Pi only keeps the latest reading.
"""

import time

import numpy as np
from numpy.typing import NDArray

BAND_COUNT = 24
"""Frequency bands per reading, spaced logarithmically from bass (first) to treble (last)."""

STALE_AFTER_SECONDS = 1.0
"""Readings older than this are treated as silence, so the strip goes dark when the listener stops."""


class AudioFeed:
    def __init__(self) -> None:
        self._levels = np.zeros(BAND_COUNT)
        self._received_at = 0.0

    def update(self, levels: NDArray[np.float64]) -> None:
        """Store a reading of `BAND_COUNT` levels, each from 0 (silent) to 1 (loud)."""
        self._levels = np.clip(levels, 0, 1)
        self._received_at = time.monotonic()

    def levels(self) -> NDArray[np.float64]:
        if time.monotonic() - self._received_at > STALE_AFTER_SECONDS:
            return np.zeros(BAND_COUNT)
        return self._levels

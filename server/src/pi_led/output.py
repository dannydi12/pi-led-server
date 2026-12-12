"""Turns a rendered frame into the bytes the strip receives.

Every frame passes through here, so brightness, the power limit and gamma are handled once for
all effects.
"""

import numpy as np
from numpy.typing import NDArray

from pi_led.color import Frame

type Pixels = NDArray[np.uint8]
"""One (red, green, blue) byte triple per LED, ready for the strip."""

MILLIAMPS_PER_CHANNEL = 20.0
"""What one WS2812B colour channel draws at full duty. A full-white LED draws three times this."""

IDLE_MILLIAMPS_PER_LED = 1.0
"""What each LED's controller draws while dark."""

GAMMA = 2.2
"""LEDs brighten linearly with duty cycle but eyes don't, so frames are gamma-encoded like a screen."""


def estimate_milliamps(duty: NDArray[np.float64]) -> float:
    """The strip's draw for duty cycles from 0 to 1 per channel."""
    return float(duty.sum()) * MILLIAMPS_PER_CHANNEL + len(duty) * IDLE_MILLIAMPS_PER_LED


def to_pixels(frame: Frame, brightness: float, max_milliamps: int) -> Pixels:
    """Apply brightness and gamma, then dim the whole frame if it would draw more than `max_milliamps`."""
    duty = np.clip(frame * brightness, 0, 1) ** GAMMA
    idle = len(duty) * IDLE_MILLIAMPS_PER_LED
    lit = estimate_milliamps(duty) - idle
    budget = max_milliamps - idle
    if lit > budget:
        duty *= budget / lit
    # Rounding down, so the bytes sent never draw more than the duty the limit allowed.
    return np.floor(duty * 255).astype(np.uint8)

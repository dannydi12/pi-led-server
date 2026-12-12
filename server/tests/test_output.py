import numpy as np
import pytest

from pi_led.color import Frame
from pi_led.output import MILLIAMPS_PER_CHANNEL, estimate_milliamps, to_pixels

LED_COUNT = 150
LARGE_SUPPLY_MILLIAMPS = 100_000


def frame_of(value: float) -> Frame:
    return np.full((LED_COUNT, 3), value)


# At 1018 mA the limited duty lands just over half a byte step, where rounding to the nearest byte
# would draw more than the supply allows.
@pytest.mark.parametrize("max_milliamps", [500, 1000, 1018, 8000])
def test_full_white_on_a_small_supply_is_dimmed_to_the_limit(max_milliamps: int) -> None:
    pixels = to_pixels(frame_of(1.0), brightness=1.0, max_milliamps=max_milliamps)

    drawn = estimate_milliamps(pixels / 255)
    one_step_on_every_channel = LED_COUNT * 3 * MILLIAMPS_PER_CHANNEL / 255
    assert max_milliamps - one_step_on_every_channel < drawn <= max_milliamps
    assert np.all(pixels == pixels[0, 0])


def test_frame_under_the_limit_is_not_dimmed() -> None:
    pixels = to_pixels(frame_of(0.2), brightness=1.0, max_milliamps=1000)

    assert estimate_milliamps(pixels / 255) < 1000
    assert np.all(pixels == np.floor(0.2**2.2 * 255))


@pytest.mark.parametrize(
    ("value", "brightness", "expected_byte"),
    [
        (1.0, 1.0, 255),
        (0.0, 1.0, 0),
        (0.5, 1.0, 55),
        (1.0, 0.5, 55),
        (1.0, 0.0, 0),
    ],
    ids=["full", "dark", "half value", "half brightness", "zero brightness"],
)
def test_brightness_then_gamma_set_each_byte(value: float, brightness: float, expected_byte: int) -> None:
    pixels = to_pixels(frame_of(value), brightness=brightness, max_milliamps=LARGE_SUPPLY_MILLIAMPS)

    assert pixels.dtype == np.uint8
    assert pixels.shape == (LED_COUNT, 3)
    assert np.all(pixels == expected_byte)

"""Colours as float arrays in sRGB space, 0 to 1 per channel.

Effects build frames in sRGB; the output stage applies brightness, the power limit and gamma
once, so no effect deals with them. Blends between two colours go through OKLab so that a fade
from red to blue passes through purple rather than a muddy grey.
"""

from typing import Annotated

import numpy as np
from numpy.typing import NDArray
from pydantic import StringConstraints

type Frame = NDArray[np.float64]
"""One colour per LED: shape (led_count, 3), sRGB values from 0 to 1."""

type HexColor = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
"""A colour written as `#rrggbb`."""


def parse_hex(color: HexColor) -> NDArray[np.float64]:
    return np.array([int(color[index : index + 2], 16) for index in (1, 3, 5)]) / 255


def solid(color: NDArray[np.float64], led_count: int) -> Frame:
    return np.tile(color, (led_count, 1))


def _srgb_to_linear(srgb: NDArray[np.float64]) -> NDArray[np.float64]:
    return np.where(srgb <= 0.04045, srgb / 12.92, ((srgb + 0.055) / 1.055) ** 2.4)


def _linear_to_srgb(linear: NDArray[np.float64]) -> NDArray[np.float64]:
    clipped = np.clip(linear, 0, 1)
    return np.where(clipped <= 0.0031308, clipped * 12.92, 1.055 * clipped ** (1 / 2.4) - 0.055)


_LMS_FROM_LINEAR = np.array(
    [
        [0.4122214708, 0.5363325363, 0.0514459929],
        [0.2119034982, 0.6806995451, 0.1073969566],
        [0.0883024619, 0.2817188376, 0.6299787005],
    ]
)
_OKLAB_FROM_LMS = np.array(
    [
        [0.2104542553, 0.7936177850, -0.0040720468],
        [1.9779984951, -2.4285922050, 0.4505937099],
        [0.0259040371, 0.7827717662, -0.8086757660],
    ]
)
_LMS_FROM_OKLAB = np.linalg.inv(_OKLAB_FROM_LMS)
_LINEAR_FROM_LMS = np.linalg.inv(_LMS_FROM_LINEAR)


def srgb_to_oklab(srgb: NDArray[np.float64]) -> NDArray[np.float64]:
    lms = _srgb_to_linear(srgb) @ _LMS_FROM_LINEAR.T
    return np.cbrt(lms) @ _OKLAB_FROM_LMS.T


def oklab_to_srgb(oklab: NDArray[np.float64]) -> NDArray[np.float64]:
    lms = (oklab @ _LMS_FROM_OKLAB.T) ** 3
    return _linear_to_srgb(lms @ _LINEAR_FROM_LMS.T)


def mix(start: NDArray[np.float64], end: NDArray[np.float64], amount: float | NDArray[np.float64]) -> Frame:
    """Blend perceptually from `start` to `end`. `amount` is 0 for start and 1 for end, or one per LED."""
    weight = np.asarray(amount)
    if weight.ndim == 1:
        weight = weight[:, np.newaxis]
    lab = srgb_to_oklab(start) * (1 - weight) + srgb_to_oklab(end) * weight
    return oklab_to_srgb(lab)


def color_temperature(kelvin: float) -> NDArray[np.float64]:
    """The colour of a black body at `kelvin`, from 1000 K (deep orange) to 12000 K (cool blue-white).

    Uses Tanner Helland's fit of the CIE 1964 data, which is close enough for lighting.
    """
    temperature = np.clip(kelvin, 1000, 12000) / 100
    if temperature <= 66:
        red = 255.0
        green = 99.4708025861 * np.log(temperature) - 161.1195681661
        blue = 0.0 if temperature <= 19 else 138.5177312231 * np.log(temperature - 10) - 305.0447927307
    else:
        red = 329.698727446 * (temperature - 60) ** -0.1332047592
        green = 288.1221695283 * (temperature - 60) ** -0.0755148492
        blue = 255.0
    return np.clip(np.array([red, green, blue]) / 255, 0, 1)

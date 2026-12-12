"""What an effect paints with: one colour, or a palette spread along the strip.

Motions that work in both (a scanner, a chase, twinkles) take a `paint` setting instead of
separate single-colour and colourful versions of the same effect.
"""

from typing import Annotated, Literal

import numpy as np
from numpy.typing import NDArray
from pydantic import BaseModel, ConfigDict, Field

from pi_led.color import Frame, HexColor, parse_hex, solid
from pi_led.palettes import PALETTES, PaletteId

GOLDEN_RATIO_STEP = 0.618034
"""A step round a palette that never lands near a colour it used recently, so a sequence of colours
taken this far apart looks random while consecutive ones always differ."""


class ColorPaint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["color"] = "color"
    color: HexColor


class PalettePaint(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["palette"] = "palette"
    palette: PaletteId


type Paint = Annotated[
    ColorPaint | PalettePaint, Field(discriminator="kind", description="One colour, or a palette of colours.")
]


def paint_at(paint: ColorPaint | PalettePaint, positions: NDArray[np.float64]) -> Frame:
    """The paint's colour at each position. A colour is the same everywhere; a palette loops every 1."""
    match paint:
        case ColorPaint(color=color):
            return solid(parse_hex(color), len(positions))
        case PalettePaint(palette=palette):
            return PALETTES[palette].sample(positions)

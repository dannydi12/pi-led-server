from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, PaletteChoice, Speed, register
from pi_led.palettes import PALETTES


class PlasmaParams(EffectParams):
    palette: PaletteChoice = "vaporwave"
    speed: Speed = 1
    scale: Annotated[
        float,
        Field(
            ge=0.25,
            le=4,
            description="How many swirls fit along the strip. Higher makes smaller, busier ones.",
            json_schema_extra={"step": 0.25},
        ),
    ] = 1


@register
class Plasma(Effect[PlasmaParams]):
    id = "plasma"
    name = "Plasma"
    description = "Waves of colour sliding past each other and merging, like a lava lamp seen side on."
    category = "ambient"
    Params = PlasmaParams

    def render(self, t: float) -> Frame:
        x = self.positions * self.params.scale
        travel = t * self.params.speed
        # Three waves of different lengths moving at different speeds; the third's position wobbles,
        # so the pattern never settles into a loop.
        waves = (
            np.sin(2 * np.pi * (1.3 * x + 0.11 * travel))
            + np.sin(2 * np.pi * (2.9 * x - 0.07 * travel))
            + np.sin(2 * np.pi * (0.7 * x + 0.4 * np.sin(2 * np.pi * 0.05 * travel)))
        )
        return PALETTES[self.params.palette].sample(waves / 6 + 0.02 * travel)

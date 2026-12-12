from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import (
    Effect,
    EffectContext,
    EffectParams,
    FrameClock,
    PaletteChoice,
    Speed,
    register,
)
from pi_led.palettes import PALETTES


class ConfettiParams(EffectParams):
    palette: PaletteChoice = "rainbow"
    speed: Speed = 1
    specks_per_second: Annotated[
        float,
        Field(
            ge=1,
            le=300,
            description="How many specks land on the strip each second.",
            json_schema_extra={"step": 1},
        ),
    ] = 40
    fade_seconds: Annotated[
        float,
        Field(
            ge=0.1,
            le=5,
            description="How long a speck takes to fade to about a third of its brightness.",
            json_schema_extra={"step": 0.1},
        ),
    ] = 0.8


@register
class Confetti(Effect[ConfettiParams]):
    id = "confetti"
    name = "Confetti"
    description = (
        "Bright specks pop up all over the strip and fade, their colours drifting through a palette."
    )
    category = "party"
    Params = ConfettiParams

    seconds_per_palette_loop = 20
    """At speed 1, how long the specks' colours take to drift once round the palette."""

    palette_spread = 0.25
    """How much of the palette the specks landing at one moment are spread across."""

    def __init__(self, params: ConfettiParams, context: EffectContext) -> None:
        super().__init__(params, context)
        self._clock = FrameClock()
        self._frame = np.zeros((self.led_count, 3))

    def render(self, t: float) -> Frame:
        elapsed_seconds = self._clock.tick(t)
        self._frame = self._frame * np.exp(-elapsed_seconds / self.params.fade_seconds)
        specks_per_led = self.params.specks_per_second / self.led_count
        chance = 1 - np.exp(-specks_per_led * elapsed_seconds)
        landing = np.flatnonzero(self.rng.random(self.led_count) < chance)
        drift = t * self.params.speed / self.seconds_per_palette_loop
        palette_positions = drift + self.rng.random(len(landing)) * self.palette_spread
        self._frame[landing] = PALETTES[self.params.palette].sample(palette_positions)
        return self._frame

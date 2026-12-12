from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectContext, EffectParams, FrameClock, register
from pi_led.effects.paint import ColorPaint, Paint, paint_at


class TwinkleParams(EffectParams):
    paint: Paint = Field(
        default=ColorPaint(color="#ffffff"),
        description="One colour, or a palette each star takes a random colour from.",
    )
    density: Annotated[
        float,
        Field(
            ge=0.01,
            le=0.5,
            description="Roughly what share of the strip is twinkling at any moment.",
            json_schema_extra={"step": 0.01},
        ),
    ] = 0.1
    twinkle_seconds: Annotated[
        float,
        Field(
            ge=0.1,
            le=5,
            description="How long each star takes to brighten and fade away.",
            json_schema_extra={"step": 0.1},
        ),
    ] = 0.6


@register
class Twinkle(Effect[TwinkleParams]):
    id = "twinkle"
    name = "Twinkle"
    description = "Stars light up at random along a dark strip and fade away."
    category = "ambient"
    Params = TwinkleParams

    def __init__(self, params: TwinkleParams, context: EffectContext) -> None:
        super().__init__(params, context)
        self._clock = FrameClock()
        self._ages = np.full(self.led_count, np.inf)
        """Seconds since each LED's star lit up; infinite while it's dark."""
        self._colors = np.zeros((self.led_count, 3))

    def render(self, t: float) -> Frame:
        elapsed_seconds = self._clock.tick(t)
        lifetime = self.params.twinkle_seconds
        self._ages += elapsed_seconds
        # A dark LED lights at this rate per second, which keeps about `density` of the strip lit.
        density = self.params.density
        rate = density / (lifetime * (1 - density))
        chance = 1 - np.exp(-rate * elapsed_seconds)
        dark = self._ages >= lifetime
        lighting = np.flatnonzero(dark & (self.rng.random(self.led_count) < chance))
        self._ages[lighting] = 0
        self._colors[lighting] = paint_at(self.params.paint, self.rng.random(len(lighting)))
        glow = np.sin(np.pi * np.clip(self._ages / lifetime, 0, 1))
        return self._colors * glow[:, np.newaxis]

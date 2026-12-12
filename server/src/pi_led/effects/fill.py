from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectContext, EffectParams, FrameClock, PaletteChoice, register
from pi_led.palettes import PALETTES


class FillParams(EffectParams):
    palette: PaletteChoice = "rainbow"
    changes_per_second: Annotated[
        float,
        Field(
            ge=1,
            le=100,
            description="How many LEDs change colour each second, across the whole strip.",
            json_schema_extra={"step": 1},
        ),
    ] = 20


@register
class Fill(Effect[FillParams]):
    id = "fill"
    name = "Random Fill"
    description = "LEDs take on random colours one at a time, filling the strip and then shifting forever."
    category = "party"
    Params = FillParams

    def __init__(self, params: FillParams, context: EffectContext) -> None:
        super().__init__(params, context)
        self._clock = FrameClock()
        self._frame = np.zeros((self.led_count, 3))

    def render(self, t: float) -> Frame:
        elapsed_seconds = self._clock.tick(t)
        changes_per_led = self.params.changes_per_second / self.led_count
        chance = 1 - np.exp(-changes_per_led * elapsed_seconds)
        changing = np.flatnonzero(self.rng.random(self.led_count) < chance)
        self._frame[changing] = PALETTES[self.params.palette].sample(self.rng.random(len(changing)))
        return self._frame.copy()

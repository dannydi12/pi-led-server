from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, Speed, register
from pi_led.effects.paint import ColorPaint, Paint, paint_at


class ChaseParams(EffectParams):
    paint: Paint = ColorPaint(color="#ff6400")
    speed: Speed = 1
    spacing: Annotated[
        int, Field(ge=2, le=10, description="How many LEDs apart the lit ones are. 3 lights every third LED.")
    ] = 3


@register
class Chase(Effect[ChaseParams]):
    id = "chase"
    name = "Chase"
    description = "Lights marching along the strip like a theatre marquee."
    category = "party"
    Params = ChaseParams

    steps_per_second = 16
    """At speed 1, how many LEDs the lights move along each second."""

    seconds_per_palette_loop = 40
    """At speed 1, how long a palette takes to drift once along the strip under the marching lights."""

    def render(self, t: float) -> Frame:
        step = int(t * self.params.speed * self.steps_per_second)
        lit = (np.arange(self.led_count) - step) % self.params.spacing == 0
        drift = t * self.params.speed / self.seconds_per_palette_loop
        colors = paint_at(self.params.paint, self.positions + drift)
        return colors * lit[:, np.newaxis]

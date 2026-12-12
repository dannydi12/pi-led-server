from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, Speed, register
from pi_led.effects.paint import ColorPaint, Paint, paint_at


class CometParams(EffectParams):
    paint: Paint = Field(
        default=ColorPaint(color="#8fd8ff"),
        description="One colour, or a palette laid along the strip that the comet lights up as it passes.",
    )
    speed: Speed = 1
    tail_length: Annotated[int, Field(ge=2, le=120, description="How many LEDs the fading tail covers.")] = 40


@register
class Comet(Effect[CometParams]):
    id = "comet"
    name = "Comet"
    description = "A bright head racing along the strip with a fading tail, wrapping round from end to start."
    category = "party"
    Params = CometParams

    seconds_per_lap = 4.0
    """At speed 1, how long the head takes to travel the whole strip."""

    def render(self, t: float) -> Frame:
        head = (t * self.params.speed / self.seconds_per_lap) % 1 * self.led_count
        behind = (head - np.arange(self.led_count)) % self.led_count
        tail = np.clip(1 - behind / self.params.tail_length, 0, 1) ** 2
        # The LED just ahead of the head brightens as the head reaches it, so the head glides.
        ahead = self.led_count - behind
        glow = np.where(ahead < 1, 1 - ahead, tail)
        return paint_at(self.params.paint, self.positions) * glow[:, np.newaxis]

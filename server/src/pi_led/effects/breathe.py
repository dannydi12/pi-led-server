import math

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, Speed, register
from pi_led.effects.paint import ColorPaint, Paint, paint_at


class BreatheParams(EffectParams):
    paint: Paint = ColorPaint(color="#4f7cff")
    speed: Speed = 1


@register
class Breathe(Effect[BreatheParams]):
    id = "breathe"
    name = "Breathe"
    description = "Slowly brightens and dims, like a sleeping laptop's light."
    category = "ambient"
    Params = BreatheParams

    seconds_per_breath = 5

    def render(self, t: float) -> Frame:
        phase = t * self.params.speed / self.seconds_per_breath
        level = 0.08 + 0.92 * (1 - math.cos(2 * math.pi * phase)) / 2
        return paint_at(self.params.paint, self.positions) * level

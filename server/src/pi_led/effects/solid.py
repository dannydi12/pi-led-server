from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, register
from pi_led.effects.paint import ColorPaint, Paint, paint_at


class SolidParams(EffectParams):
    paint: Paint = ColorPaint(color="#ffb46b")


@register
class Solid(Effect[SolidParams]):
    id = "solid"
    name = "Solid"
    description = "One steady colour, or a palette laid along the strip."
    category = "ambient"
    Params = SolidParams

    def render(self, t: float) -> Frame:
        return paint_at(self.params.paint, self.positions)

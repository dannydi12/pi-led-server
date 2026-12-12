from typing import Annotated

from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, PaletteChoice, Speed, register
from pi_led.palettes import PALETTES


class FlowParams(EffectParams):
    palette: PaletteChoice = "rainbow"
    speed: Speed = 1
    spread: Annotated[
        float,
        Field(
            ge=0,
            le=4,
            description="How often the palette repeats along the strip. 0 fades the whole strip together.",
            json_schema_extra={"step": 0.25},
        ),
    ] = 1


@register
class Flow(Effect[FlowParams]):
    id = "flow"
    name = "Flow"
    description = "A palette scrolling along the strip, or fading through its colours all at once."
    category = "ambient"
    Params = FlowParams

    seconds_per_loop = 10
    """At speed 1, how long one colour takes to travel the whole palette."""

    def render(self, t: float) -> Frame:
        offset = t * self.params.speed / self.seconds_per_loop
        return PALETTES[self.params.palette].sample(self.positions * self.params.spread + offset)

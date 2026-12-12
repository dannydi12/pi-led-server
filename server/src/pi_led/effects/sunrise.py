from typing import Annotated

from pydantic import Field

from pi_led.color import Frame, color_temperature, solid
from pi_led.effects.base import Effect, EffectParams, register


class SunriseParams(EffectParams):
    minutes: Annotated[int, Field(ge=1, le=60, description="How long it takes to reach full daylight.")] = 20
    kelvin: Annotated[
        int,
        Field(
            ge=2500,
            le=6500,
            description="The colour temperature it ends on. Lower is warmer.",
            json_schema_extra={"step": 100},
        ),
    ] = 4000


@register
class Sunrise(Effect[SunriseParams]):
    id = "sunrise"
    name = "Sunrise"
    description = "Wakes you gently: rises from a dim ember to warm daylight, then stays on."
    category = "signal"
    Params = SunriseParams

    starting_kelvin = 1000

    def render(self, t: float) -> Frame:
        progress = min(t / (self.params.minutes * 60), 1)
        eased = progress * progress * (3 - 2 * progress)
        kelvin = self.starting_kelvin + (self.params.kelvin - self.starting_kelvin) * eased
        return solid(color_temperature(kelvin) * eased, self.led_count)

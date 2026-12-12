import math
from typing import Annotated

from pydantic import Field

from pi_led.color import Frame, parse_hex, solid
from pi_led.effects.base import ColorChoice, Effect, EffectParams, register
from pi_led.effects.pulse import pulse_level


class SignalParams(EffectParams):
    color: ColorChoice = "#f53242"
    pulses: Annotated[int, Field(ge=1, le=10, description="How many times it fades in.")] = 1
    fade_in_seconds: Annotated[
        float,
        Field(
            ge=0,
            le=3600,
            description="How long each fade in takes. Up to an hour, for waking up slowly.",
            json_schema_extra={"step": 0.1},
        ),
    ] = 1
    hold_seconds: Annotated[
        float,
        Field(
            ge=0.05,
            le=60,
            description="How long each pulse stays fully lit.",
            json_schema_extra={"step": 0.1},
        ),
    ] = 0.05
    fade_out_seconds: Annotated[
        float,
        Field(ge=0, le=60, description="How long each fade out takes.", json_schema_extra={"step": 0.1}),
    ] = 1
    pause_seconds: Annotated[
        float,
        Field(
            ge=0, le=60, description="How long it stays dark between pulses.", json_schema_extra={"step": 0.1}
        ),
    ] = 0
    stay_lit: Annotated[
        bool, Field(description="Stay lit after the last fade in, instead of fading out and going dark.")
    ] = False


@register
class Signal(Effect[SignalParams]):
    id = "signal"
    name = "Signal"
    description = "Fades a colour in and out a set number of times, then stays lit or goes dark."
    category = "signal"
    Params = SignalParams

    def render(self, t: float) -> Frame:
        params = self.params
        seconds_per_pulse = (
            params.fade_in_seconds + params.hold_seconds + params.fade_out_seconds + params.pause_seconds
        )
        pulse_index = min(int(t // seconds_per_pulse), params.pulses - 1)
        is_last_pulse = pulse_index == params.pulses - 1
        hold_seconds = math.inf if params.stay_lit and is_last_pulse else params.hold_seconds
        level = pulse_level(
            t - pulse_index * seconds_per_pulse, params.fade_in_seconds, hold_seconds, params.fade_out_seconds
        )
        return solid(parse_hex(params.color) * level, self.led_count)

from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, register
from pi_led.effects.paint import GOLDEN_RATIO_STEP, ColorPaint, Paint, paint_at


def pulse_level(
    seconds: float, fade_in_seconds: float, hold_seconds: float, fade_out_seconds: float
) -> float:
    """How lit one pulse is `seconds` after it starts: rising, held at 1, falling, then 0 for good."""
    if seconds < fade_in_seconds:
        return seconds / fade_in_seconds
    if seconds < fade_in_seconds + hold_seconds:
        return 1.0
    fading_seconds = seconds - fade_in_seconds - hold_seconds
    if fading_seconds < fade_out_seconds:
        return 1 - fading_seconds / fade_out_seconds
    return 0.0


class PulseParams(EffectParams):
    paint: Paint = ColorPaint(color="#ff0000")
    fade_in_seconds: Annotated[
        float,
        Field(
            ge=0,
            le=30,
            description="How long each pulse takes to brighten.",
            json_schema_extra={"step": 0.05},
        ),
    ] = 1
    hold_seconds: Annotated[
        float,
        Field(
            ge=0.05,
            le=30,
            description="How long each pulse stays fully lit.",
            json_schema_extra={"step": 0.05},
        ),
    ] = 0.05
    fade_out_seconds: Annotated[
        float,
        Field(
            ge=0, le=30, description="How long each pulse takes to go dark.", json_schema_extra={"step": 0.05}
        ),
    ] = 1
    pause_seconds: Annotated[
        float,
        Field(
            ge=0,
            le=30,
            description="How long it stays dark between pulses.",
            json_schema_extra={"step": 0.05},
        ),
    ] = 0
    color_step: Annotated[
        float,
        Field(
            ge=0,
            le=1,
            description=(
                "With a palette, how far along it each pulse moves. 0.5 alternates between two colours; "
                "0.618 jumps around so the colours look random."
            ),
            json_schema_extra={"step": 0.01},
        ),
    ] = GOLDEN_RATIO_STEP


@register
class Pulse(Effect[PulseParams]):
    id = "pulse"
    name = "Pulse"
    description = (
        "The whole strip pulses over and over: soft swells, sharp flashes or a strobe, "
        "in one colour or stepping through a palette."
    )
    category = "party"
    Params = PulseParams

    def render(self, t: float) -> Frame:
        params = self.params
        seconds_per_pulse = (
            params.fade_in_seconds + params.hold_seconds + params.fade_out_seconds + params.pause_seconds
        )
        pulse_number, seconds_into_pulse = divmod(t, seconds_per_pulse)
        level = pulse_level(
            seconds_into_pulse, params.fade_in_seconds, params.hold_seconds, params.fade_out_seconds
        )
        palette_position = np.full(self.led_count, pulse_number * params.color_step)
        return paint_at(params.paint, palette_position) * level

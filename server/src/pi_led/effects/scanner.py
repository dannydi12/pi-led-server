from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, Speed, register
from pi_led.effects.paint import ColorPaint, Paint, paint_at


class ScannerParams(EffectParams):
    paint: Paint = ColorPaint(color="#ff0000")
    speed: Speed = 1
    width: Annotated[int, Field(ge=1, le=60, description="How many LEDs the moving eye covers.")] = 12


@register
class Scanner(Effect[ScannerParams]):
    id = "scanner"
    name = "Scanner"
    description = "An eye of light sweeping back and forth, with soft edges."
    category = "party"
    Params = ScannerParams

    seconds_per_sweep = 2.5
    """At speed 1, how long the eye takes to cross the strip once."""

    def render(self, t: float) -> Frame:
        sweeps = t * self.params.speed / self.seconds_per_sweep
        # Goes 1 → 0 → 1 as the eye crosses the strip and comes back.
        travel = abs((sweeps % 2) - 1)
        center = travel * (self.led_count - 1)
        distance = np.abs(np.arange(self.led_count) - center)
        glow = np.clip(1 - distance / (self.params.width / 2), 0, 1) ** 1.5
        colors = paint_at(self.params.paint, self.positions + sweeps / 4)
        return colors * glow[:, np.newaxis]

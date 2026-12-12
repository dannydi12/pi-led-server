import numpy as np

from pi_led.color import Frame, mix
from pi_led.effects.base import Effect, EffectParams, PaletteChoice, Speed, register
from pi_led.effects.paint import GOLDEN_RATIO_STEP
from pi_led.palettes import PALETTES


class WipeParams(EffectParams):
    palette: PaletteChoice = "rainbow"
    speed: Speed = 1


@register
class Wipe(Effect[WipeParams]):
    id = "wipe"
    name = "Wipe"
    description = "Each new colour sweeps along the strip from end to end, painting over the last."
    category = "ambient"
    Params = WipeParams

    seconds_per_wipe = 3.0
    """At speed 1, how long one colour takes to cross the strip."""

    def render(self, t: float) -> Frame:
        wipe_number, progress = divmod(t * self.params.speed / self.seconds_per_wipe, 1)
        palette = PALETTES[self.params.palette]
        colors = palette.sample(np.array([wipe_number - 1, wipe_number]) * GOLDEN_RATIO_STEP)
        front = progress * self.led_count
        # The LED under the front is partly painted, so the edge glides instead of stepping.
        painted = np.clip(front - np.arange(self.led_count, dtype=np.float64), 0, 1)
        return mix(colors[0], colors[1], painted)

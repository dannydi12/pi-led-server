import numpy as np

from pi_led.color import Frame, mix, parse_hex
from pi_led.effects.base import Effect, EffectParams, PaletteChoice, Speed, register
from pi_led.palettes import PALETTES


class OceanParams(EffectParams):
    palette: PaletteChoice = "ocean"
    speed: Speed = 1


@register
class Ocean(Effect[OceanParams]):
    id = "ocean"
    name = "Ocean"
    description = "Waves rolling along the strip, deep in the troughs, bright with foam on the crests."
    category = "ambient"
    Params = OceanParams

    palette_depth = 0.6
    """How far along the palette a wave reaches from trough to crest. The ocean palette runs from deep
    blue to its lightest cyan over this stretch, rather than looping back to blue."""

    foam_from = 0.82
    """How high a wave has to be before its crest starts turning white."""

    def render(self, t: float) -> Frame:
        x = self.positions
        travel = t * self.params.speed
        # A long swell, a shorter wave crossing it the other way, and fast ripples on top.
        height = (
            0.55 * np.sin(2 * np.pi * (2.1 * x - 0.09 * travel))
            + 0.3 * np.sin(2 * np.pi * (4.7 * x + 0.05 * travel) + 1.1)
            + 0.15 * np.sin(2 * np.pi * (11.3 * x - 0.31 * travel) + 2.3)
        )
        height = (height + 1) / 2
        water = PALETTES[self.params.palette].sample(height * self.palette_depth)
        foam = np.clip((height - self.foam_from) / (1 - self.foam_from), 0, 1) ** 2
        waves = mix(water, parse_hex("#ffffff"), foam)
        return waves * (0.3 + 0.7 * height)[:, np.newaxis]

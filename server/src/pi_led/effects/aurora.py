import numpy as np

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectParams, PaletteChoice, Speed, register
from pi_led.palettes import PALETTES


class AuroraParams(EffectParams):
    palette: PaletteChoice = "aurora"
    speed: Speed = 1


@register
class Aurora(Effect[AuroraParams]):
    id = "aurora"
    name = "Aurora"
    description = "Slow curtains of northern lights drifting and folding across a dark sky."
    category = "ambient"
    Params = AuroraParams

    night_glow = 0.05
    """How bright the sky is between curtains, so the strip never goes fully dark."""

    def render(self, t: float) -> Frame:
        x = self.positions
        travel = t * self.params.speed
        # Three slow waves drifting at different speeds and directions make curtains that grow,
        # merge and part without ever repeating exactly.
        curtains = (
            np.sin(2 * np.pi * (1.7 * x + 0.031 * travel))
            + 0.7 * np.sin(2 * np.pi * (3.3 * x - 0.047 * travel) + 1.3)
            + 0.5 * np.sin(2 * np.pi * (0.6 * x + 0.019 * travel) + 4.2)
        ) / 2.2
        # Raising to a power after the shift leaves dark gaps of sky between the brightest folds.
        brightness = np.clip(curtains * 1.1 + 0.35, 0, 1) ** 1.6
        # Fine folds rippling through each curtain.
        folds = 0.85 + 0.15 * np.sin(2 * np.pi * (23 * x + 0.3 * travel))
        level = self.night_glow + (1 - self.night_glow) * brightness * folds
        colors = PALETTES[self.params.palette].sample(0.3 * x + 0.12 * curtains + 0.01 * travel)
        return colors * level[:, np.newaxis]

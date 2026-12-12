import numpy as np

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectContext, FrameClock, NoParams, register
from pi_led.effects.sound import Loudness, approach, distance_from_center

EDGE_WIDTH = 0.12
"""How soft each bar's end is, as a share of half the strip."""


@register
class Energy(Effect[NoParams]):
    id = "energy"
    name = "Energy"
    description = (
        "Light spreading out from the middle as the music gets louder: red for bass, green for the mids, "
        "blue for treble, mixing to white where they overlap."
    )
    category = "audio"
    Params = NoParams

    def __init__(self, params: NoParams, context: EffectContext) -> None:
        super().__init__(params, context)
        self._clock = FrameClock()
        self._loudness = Loudness()
        self._reach = np.zeros(3)
        """How far bass, mids and treble each spread from the middle, from 0 to the ends of the strip."""
        self._distances = distance_from_center(self.led_count)

    def render(self, t: float) -> Frame:
        elapsed_seconds = self._clock.tick(t)
        levels = self._loudness.scale(self.context.audio.levels(), elapsed_seconds)
        thirds = levels.reshape(3, -1).mean(axis=1)
        self._reach = approach(self._reach, thirds, 0.01, 0.16, elapsed_seconds)
        return np.clip((self._reach - self._distances[:, np.newaxis]) / EDGE_WIDTH + 0.5, 0, 1)

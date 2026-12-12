import numpy as np

from pi_led.audio import BAND_COUNT
from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectContext, FrameClock, NoParams, register
from pi_led.effects.sound import Loudness, approach, distance_from_center


@register
class Spectrum(Effect[NoParams]):
    id = "spectrum"
    name = "Spectrum"
    description = (
        "Sound laid out across the strip, bass in the middle and treble at the ends: blue for how loud, "
        "red for a sudden punch, green for change."
    )
    category = "audio"
    Params = NoParams

    def __init__(self, params: NoParams, context: EffectContext) -> None:
        super().__init__(params, context)
        self._clock = FrameClock()
        self._loudness = Loudness()
        self._floor = np.zeros(BAND_COUNT)
        """Each band's recent quietest level: it drops at once and creeps back up over a second or two."""
        self._punch = np.zeros(BAND_COUNT)
        self._level = np.zeros(BAND_COUNT)
        self._recent = np.zeros(BAND_COUNT)
        """Each band's level a moment ago, to measure how fast it's changing."""
        self._band_positions = np.linspace(0, 1, BAND_COUNT)
        self._distances = distance_from_center(self.led_count)

    def render(self, t: float) -> Frame:
        elapsed_seconds = self._clock.tick(t)
        levels = self._loudness.scale(self.context.audio.levels(), elapsed_seconds)
        self._floor = approach(self._floor, levels, 1.6, 0.01, elapsed_seconds)
        self._punch = approach(self._punch, levels - self._floor, 0.01, 0.08, elapsed_seconds)
        self._level = approach(self._level, levels, 0.025, 0.16, elapsed_seconds)
        change = np.abs(self._level - self._recent)
        self._recent = approach(self._recent, self._level, 0.1, 0.1, elapsed_seconds)
        bands = np.stack([self._punch, change, self._level], axis=1)
        return np.stack(
            [np.interp(self._distances, self._band_positions, bands[:, channel]) for channel in range(3)],
            axis=1,
        ).clip(0, 1)

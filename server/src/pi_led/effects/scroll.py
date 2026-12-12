import math

import numpy as np

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectContext, EffectParams, FrameClock, Speed, register
from pi_led.effects.sound import Loudness

FADE_SECONDS = 0.8
"""How long colour takes to fade to about a third as it scrolls out from the middle."""


class ScrollParams(EffectParams):
    speed: Speed = 1


@register
class Scroll(Effect[ScrollParams]):
    id = "scroll"
    name = "Scroll"
    description = (
        "The sound's colour born in the middle of the strip and scrolling out to both ends: red for bass, "
        "green for the mids, blue for treble."
    )
    category = "audio"
    Params = ScrollParams

    leds_per_second = 60
    """At speed 1, how fast colour scrolls out from the middle."""

    def __init__(self, params: ScrollParams, context: EffectContext) -> None:
        super().__init__(params, context)
        self._clock = FrameClock()
        self._loudness = Loudness()
        self._history = np.zeros(((self.led_count + 1) // 2, 3))
        """The colour at each step out from the middle, newest first."""
        self._unscrolled_leds = 0.0
        """How far the colour has scrolled since it last moved a whole LED."""
        middle = (self.led_count - 1) / 2
        self._history_index = np.abs(np.arange(self.led_count) - middle).astype(np.int64)

    def render(self, t: float) -> Frame:
        elapsed_seconds = self._clock.tick(t)
        levels = self._loudness.scale(self.context.audio.levels(), elapsed_seconds) ** 2
        color = levels.reshape(3, -1).max(axis=1)
        self._unscrolled_leds += elapsed_seconds * self.params.speed * self.leds_per_second
        shift = min(int(self._unscrolled_leds), len(self._history))
        self._unscrolled_leds -= int(self._unscrolled_leds)
        self._history = np.roll(self._history, shift, axis=0) * math.exp(-elapsed_seconds / FADE_SECONDS)
        self._history[: max(shift, 1)] = color
        return self._history[self._history_index]

from typing import Annotated

import numpy as np
from numpy.typing import NDArray
from pydantic import Field

from pi_led.color import Frame, parse_hex
from pi_led.effects.base import ColorChoice, Effect, EffectContext, EffectParams, register


class LightningParams(EffectParams):
    color: ColorChoice = "#d6e2ff"
    strikes_per_minute: Annotated[
        float,
        Field(
            ge=1,
            le=60,
            description="On average, how many strikes there are each minute.",
            json_schema_extra={"step": 1},
        ),
    ] = 10


@register
class Lightning(Effect[LightningParams]):
    id = "lightning"
    name = "Lightning"
    description = (
        "A dark, stormy sky lit now and then by a bolt that flickers a few times along part of the strip."
    )
    category = "ambient"
    Params = LightningParams

    sky_glow = 0.15
    """How brightly a bolt lights the rest of the sky, as a share of the bolt itself."""

    def __init__(self, params: LightningParams, context: EffectContext) -> None:
        super().__init__(params, context)
        self._strike_started_at = -np.inf
        self._flash_starts = np.zeros(0)
        """When each flash of the current strike begins, in seconds after the strike starts."""
        self._flash_ends = np.zeros(0)
        self._flash_levels = np.zeros(0)
        self._bolt: NDArray[np.float64] = np.zeros(self.led_count)
        """How strongly each LED is lit by the current bolt, 0 to 1."""
        self._next_strike_at = self._seconds_to_next_strike()

    def render(self, t: float) -> Frame:
        if t >= self._next_strike_at:
            self._strike(t)
        seconds_into_strike = t - self._strike_started_at
        flashing = (self._flash_starts <= seconds_into_strike) & (seconds_into_strike < self._flash_ends)
        level = float(self._flash_levels[flashing].max(initial=0))
        glow = self.sky_glow + (1 - self.sky_glow) * self._bolt
        return parse_hex(self.params.color) * (level * glow)[:, np.newaxis]

    def _strike(self, t: float) -> None:
        """Start a bolt now: a few flashes of different strengths on one stretch of the strip."""
        flash_count = int(self.rng.integers(2, 6))
        durations = self.rng.uniform(0.03, 0.12, flash_count)
        gaps = self.rng.uniform(0.04, 0.25, flash_count)
        self._flash_starts = np.concatenate(([0.0], np.cumsum(durations + gaps)[:-1]))
        self._flash_ends = self._flash_starts + durations
        self._flash_levels = self.rng.uniform(0.4, 1, flash_count)
        center = self.rng.uniform(0, self.led_count)
        half_width = self.rng.uniform(0.08, 0.25) * self.led_count
        distance = np.abs(np.arange(self.led_count) - center)
        self._bolt = np.clip(1 - distance / half_width, 0, 1) ** 0.5
        self._strike_started_at = t
        self._next_strike_at = t + self._seconds_to_next_strike()

    def _seconds_to_next_strike(self) -> float:
        """A random wait, counted from the start of a strike, so strikes average `strikes_per_minute`.

        A strike that comes while another is still flashing replaces it.
        """
        return float(self.rng.exponential(60 / self.params.strikes_per_minute))

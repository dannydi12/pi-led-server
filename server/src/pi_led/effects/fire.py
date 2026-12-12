"""Flames simulated as heat rising along the strip, coloured by a palette from cold to hot.

Each moment the heat cools a little everywhere, drifts up and spreads out, and new sparks flare at
the base of each flame. The simulation runs at a fixed rate whatever the frame rate, so flames
rise at the same pace on any machine.
"""

from typing import Annotated

import numpy as np
from pydantic import Field

from pi_led.color import Frame
from pi_led.effects.base import Effect, EffectContext, EffectParams, PaletteChoice, register
from pi_led.palettes import PALETTES

STEPS_PER_SECOND = 60

MAX_STEPS_PER_FRAME = 30
"""If frames fall behind, simulate at most half a second: heat older than that has died out anyway."""

SPARK_CELLS = 7
"""How many cells at the base of a flame a new spark can land in."""


class FireParams(EffectParams):
    palette: PaletteChoice = Field(
        default="fire", description="The colours it burns through, from the coldest stop to the hottest."
    )
    flames: Annotated[
        int,
        Field(
            ge=1,
            le=15,
            description=(
                "How many flames burn side by side. Every second flame burns from the other end, "
                "so they rise towards each other in pairs."
            ),
        ),
    ] = 2
    cooling: Annotated[
        float,
        Field(
            ge=0.2,
            le=2,
            description="How fast the flames cool as they rise. Lower makes taller flames.",
            json_schema_extra={"step": 0.1},
        ),
    ] = 1.3
    sparking: Annotated[
        float,
        Field(
            ge=0.05,
            le=0.9,
            description="How likely a new spark is at each flame's base each moment. Higher burns fiercer.",
            json_schema_extra={"step": 0.05},
        ),
    ] = 0.45


@register
class Fire(Effect[FireParams]):
    id = "fire"
    name = "Fire"
    description = "Flickering flames that rise, cool and spark along the strip."
    category = "ambient"
    Params = FireParams

    def __init__(self, params: FireParams, context: EffectContext) -> None:
        super().__init__(params, context)
        led_count, flames = self.led_count, params.flames
        leds = np.arange(led_count)
        # The strip is shared out into one stretch of LEDs per flame, and every second flame burns
        # from the far end of its stretch, so each flame's base is always on the strip.
        self._flame_of_led = leds * flames // led_count
        """Which flame each LED belongs to, counted from the data input."""
        stretch_starts = np.searchsorted(self._flame_of_led, np.arange(flames))
        stretch_ends = np.append(stretch_starts[1:], led_count)
        self._cell_of_led = np.where(
            self._flame_of_led % 2 == 0,
            leds - stretch_starts[self._flame_of_led],
            stretch_ends[self._flame_of_led] - 1 - leds,
        )
        """How far each LED is from its flame's base, in cells."""
        longest_stretch = -(-led_count // flames)
        self._heat = np.zeros((flames, longest_stretch))
        """Each flame's heat from its base upwards, 0 cold to 1 white hot."""
        self._simulated_until = 0.0

    def render(self, t: float) -> Frame:
        steps_due = int((t - self._simulated_until) * STEPS_PER_SECOND)
        self._simulated_until += steps_due / STEPS_PER_SECOND
        for _ in range(min(steps_due, MAX_STEPS_PER_FRAME)):
            self._step()
        palette = PALETTES[self.params.palette]
        # Heat runs from the palette's first stop to its last, rather than looping back to the first.
        hottest = (len(palette.stops) - 1) / len(palette.stops)
        return palette.sample(self._heat[self._flame_of_led, self._cell_of_led] * hottest)

    def _step(self) -> None:
        flames, flame_length = self._heat.shape
        # Cooling is shared out along the flame, so a longer flame cools less per cell and the
        # flames reach the same share of their length whatever the strip's size.
        most_cooling = self.params.cooling * (2.2 / flame_length + 0.008)
        self._heat = np.clip(self._heat - self.rng.uniform(0, most_cooling, self._heat.shape), 0, 1)
        # Heat drifts up: each cell takes in the two cells below it, weighted to the lower one.
        self._heat[:, 2:] = (self._heat[:, 1:-1] + 2 * self._heat[:, :-2]) / 3
        sparking = self.rng.random(flames) < self.params.sparking
        cells = self.rng.integers(0, min(SPARK_CELLS, flame_length), flames)
        sparks = self.rng.uniform(0.63, 1, flames)
        self._heat[sparking, cells[sparking]] = np.minimum(
            self._heat[sparking, cells[sparking]] + sparks[sparking], 1
        )

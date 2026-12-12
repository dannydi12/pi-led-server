"""The contract every effect follows, and the registry the API lists them from.

An effect is a class with a pydantic `Params` model and a `render(t)` method that returns the
whole strip's colours `t` seconds after the effect started. The engine calls `render` at a fixed
frame rate, so effects never sleep or loop: their speed comes from `t`, they stop the moment
another scene is chosen, and any frame can be checked in a test by calling `render` directly.

The `Params` model is the single definition of an effect's settings: it validates API requests,
and its JSON schema is what the web remote builds its controls from.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Annotated, ClassVar, Literal

import numpy as np
from pydantic import BaseModel, ConfigDict, Field

from pi_led.audio import AudioFeed
from pi_led.color import Frame, HexColor
from pi_led.palettes import PaletteId

type Category = Literal["ambient", "party", "signal", "audio"]

type Speed = Annotated[
    float,
    Field(
        ge=0.1, le=5, description="How fast it moves. 1 is the normal pace.", json_schema_extra={"step": 0.1}
    ),
]

type PaletteChoice = Annotated[PaletteId, Field(description="The colours it paints with.")]

type ColorChoice = Annotated[
    HexColor, Field(description="The colour it uses.", json_schema_extra={"format": "color"})
]


class EffectParams(BaseModel):
    """Base for each effect's settings. Every field has a default, so `{}` is always a valid request."""

    model_config = ConfigDict(extra="forbid", frozen=True)


class NoParams(EffectParams):
    pass


@dataclass(frozen=True)
class EffectContext:
    """What an effect may use besides its own settings."""

    led_count: int
    rng: np.random.Generator
    """The only source of randomness effects use, so a seeded generator makes them repeatable in tests."""
    audio: AudioFeed


class Effect[ParamsT: EffectParams](ABC):
    id: ClassVar[str]
    name: ClassVar[str]
    description: ClassVar[str]
    category: ClassVar[Category]
    Params: ClassVar[type[EffectParams]]

    def __init__(self, params: ParamsT, context: EffectContext) -> None:
        self._params = params
        self.context = context
        self.led_count = context.led_count
        self.rng = context.rng
        self.positions = np.linspace(0, 1, context.led_count, endpoint=False)
        """Each LED's place along the strip, from 0 at the data input towards 1 at the far end."""

    @property
    def params(self) -> ParamsT:
        return self._params

    @abstractmethod
    def render(self, t: float) -> Frame:
        """The strip's colours `t` seconds after the effect started.

        Called with increasing `t`, once per frame. Effects with state (twinkles, fire) advance it
        here, using the time since the previous call.
        """


class FrameClock:
    """Measures the time between frames, for effects whose state (sparks, heat) moves on each frame."""

    def __init__(self) -> None:
        self._previous_t = 0.0

    def tick(self, t: float) -> float:
        """Seconds since the previous tick, or since the effect started on the first one."""
        elapsed_seconds = t - self._previous_t
        self._previous_t = t
        return elapsed_seconds


EFFECTS: dict[str, type[Effect[EffectParams]]] = {}


def register[EffectT: type[Effect[EffectParams]]](effect: EffectT) -> EffectT:
    """Class decorator that makes an effect selectable through the API."""
    if effect.id in EFFECTS:
        raise ValueError(f"Two effects share the id {effect.id!r}")
    EFFECTS[effect.id] = effect
    return effect

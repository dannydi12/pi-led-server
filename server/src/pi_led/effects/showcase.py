"""A playlist of scenes, shown one after another on a loop."""

from bisect import bisect_right
from itertools import accumulate
from typing import Annotated, Self

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from pi_led.color import Frame
from pi_led.effects.base import EFFECTS, Effect, EffectContext, EffectParams, register
from pi_led.effects.chase import Chase, ChaseParams
from pi_led.effects.fill import Fill, FillParams
from pi_led.effects.flow import Flow, FlowParams
from pi_led.effects.paint import ColorPaint, PalettePaint
from pi_led.effects.pulse import Pulse, PulseParams
from pi_led.effects.scanner import Scanner, ScannerParams
from pi_led.effects.twinkle import Twinkle, TwinkleParams


class ShowcaseStep(BaseModel):
    """One scene in the playlist and how long it plays."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    effect: str = Field(description="An effect id from `GET /api/effects`.")
    params: dict[str, JsonValue] = Field(
        default_factory=dict[str, JsonValue],
        description="The effect's settings, matching its `params_schema`. Missing ones take their defaults.",
    )
    seconds: Annotated[float, Field(ge=1, le=600, description="How long this scene plays.")]

    @model_validator(mode="after")
    def _check_effect_and_params(self) -> Self:
        if self.effect not in EFFECTS:
            raise ValueError(f"Unknown effect {self.effect!r}")
        self.effect_params()
        return self

    def effect_params(self) -> EffectParams:
        return EFFECTS[self.effect].Params.model_validate(self.params)

    @classmethod
    def of[ParamsT: EffectParams](
        cls, effect: type[Effect[ParamsT]], params: ParamsT, seconds: float
    ) -> Self:
        """A step built from an effect's own typed settings, so the playlist is type-checked."""
        return cls(effect=effect.id, params=params.model_dump(mode="json"), seconds=seconds)


RAINBOW = PalettePaint(palette="rainbow")

SHOW_OFF_STEPS = (
    ShowcaseStep.of(Twinkle, TwinkleParams(paint=RAINBOW, density=0.15), 8),
    ShowcaseStep.of(Fill, FillParams(palette="rainbow", changes_per_second=40), 12),
    ShowcaseStep.of(Flow, FlowParams(palette="rainbow", speed=0.5), 12),
    ShowcaseStep.of(Flow, FlowParams(palette="rainbow", speed=3), 8),
    ShowcaseStep.of(Chase, ChaseParams(paint=RAINBOW), 12),
    ShowcaseStep.of(Chase, ChaseParams(paint=ColorPaint(color="#ff6400"), speed=1.2), 8),
    ShowcaseStep.of(Scanner, ScannerParams(paint=ColorPaint(color="#00ff00"), speed=0.5, width=20), 10),
    ShowcaseStep.of(Scanner, ScannerParams(paint=RAINBOW, speed=0.5, width=20), 10),
    ShowcaseStep.of(Scanner, ScannerParams(paint=ColorPaint(color="#ff0000"), speed=0.5, width=20), 10),
    ShowcaseStep.of(
        Pulse,
        PulseParams(
            paint=PalettePaint(palette="police"),
            fade_in_seconds=0,
            hold_seconds=0.3,
            fade_out_seconds=0,
            color_step=0.5,
        ),
        9,
    ),
    ShowcaseStep.of(Flow, FlowParams(palette="rainbow", speed=3, spread=0), 10),
    ShowcaseStep.of(
        Pulse, PulseParams(paint=RAINBOW, fade_in_seconds=0, hold_seconds=0.5, fade_out_seconds=0), 10
    ),
    ShowcaseStep.of(
        Pulse,
        PulseParams(
            paint=RAINBOW, fade_in_seconds=2, hold_seconds=0.05, fade_out_seconds=1, pause_seconds=0.5
        ),
        21,
    ),
)
"""A tour of the classic light shows: twinkles, fills, rainbows, chases, scanners, flashes and fades."""


class ShowcaseParams(EffectParams):
    steps: tuple[ShowcaseStep, ...] = Field(
        default=SHOW_OFF_STEPS,
        min_length=1,
        description="The scenes to play, in order, before starting again.",
    )


@register
class Showcase(Effect[ShowcaseParams]):
    id = "showcase"
    name = "Showcase"
    description = "Plays a list of scenes one after another, each for a set time, then starts again."
    category = "party"
    Params = ShowcaseParams

    def __init__(self, params: ShowcaseParams, context: EffectContext) -> None:
        super().__init__(params, context)
        step_ends = list(accumulate(step.seconds for step in params.steps))
        self._playlist_seconds = step_ends[-1]
        self._step_starts = [0.0, *step_ends[:-1]]
        """When each step begins, in seconds from the start of the playlist."""
        self._playing: tuple[float, int] = (0, 0)
        """The loop number and step index that are showing."""
        self._step_effect = self._build(0)

    def render(self, t: float) -> Frame:
        loop_number, seconds_into_loop = divmod(t, self._playlist_seconds)
        step_index = bisect_right(self._step_starts, seconds_into_loop) - 1
        if (loop_number, step_index) != self._playing:
            self._playing = (loop_number, step_index)
            self._step_effect = self._build(step_index)
        step_started_at = loop_number * self._playlist_seconds + self._step_starts[step_index]
        return self._step_effect.render(t - step_started_at)

    def _build(self, step_index: int) -> Effect[EffectParams]:
        step = self.params.steps[step_index]
        return EFFECTS[step.effect](step.effect_params(), self.context)

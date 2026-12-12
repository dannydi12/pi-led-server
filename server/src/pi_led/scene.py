from typing import Self

from pydantic import BaseModel, ConfigDict, Field, JsonValue, model_validator

from pi_led.effects import EFFECTS, Effect, EffectParams
from pi_led.effects.base import EffectContext


class Scene(BaseModel):
    """An effect and its settings: what the strip should be showing."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    effect: str = Field(description="An effect id from `GET /api/effects`.")
    params: dict[str, JsonValue] = Field(
        default_factory=dict[str, JsonValue],
        description="The effect's settings, matching its `params_schema`. Missing ones take their defaults.",
    )

    @model_validator(mode="after")
    def _check_effect_and_params(self) -> Self:
        if self.effect not in EFFECTS:
            raise ValueError(f"Unknown effect {self.effect!r}")
        self.effect_params()
        return self

    def effect_params(self) -> EffectParams:
        return EFFECTS[self.effect].Params.model_validate(self.params)

    def with_defaults(self) -> "Scene":
        """The same scene with every setting written out, as the web remote shows it."""
        return Scene(effect=self.effect, params=self.effect_params().model_dump(mode="json"))

    def build(self, context: EffectContext) -> Effect[EffectParams]:
        return EFFECTS[self.effect](self.effect_params(), context)

    @classmethod
    def of[ParamsT: EffectParams](cls, effect: type[Effect[ParamsT]], params: ParamsT) -> Self:
        """A scene built from an effect's own typed settings, so presets and tests are type-checked."""
        return cls(effect=effect.id, params=params.model_dump(mode="json"))

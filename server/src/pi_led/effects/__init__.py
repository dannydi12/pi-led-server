"""Every effect, imported here so that each registers itself in `EFFECTS`."""

from pi_led.effects import breathe, flow, scanner, solid, sunrise
from pi_led.effects.base import EFFECTS, Effect, EffectParams

__all__ = ["EFFECTS", "Effect", "EffectParams", "breathe", "flow", "scanner", "solid", "sunrise"]

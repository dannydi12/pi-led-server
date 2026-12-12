"""Named scenes the web remote offers as one-tap buttons.

Every light show from the original project is here under its old name, so none is lost now that
several of them share one effect with different paint.
"""

from dataclasses import dataclass

from pi_led.effects.breathe import Breathe, BreatheParams
from pi_led.effects.flow import Flow, FlowParams
from pi_led.effects.paint import ColorPaint, PalettePaint
from pi_led.effects.scanner import Scanner, ScannerParams
from pi_led.effects.solid import Solid, SolidParams
from pi_led.effects.sunrise import Sunrise, SunriseParams
from pi_led.scene import Scene


@dataclass(frozen=True)
class Preset:
    id: str
    name: str
    description: str
    scene: Scene


PRESETS: tuple[Preset, ...] = (
    Preset(
        "set-color",
        "Set Color",
        "One steady colour.",
        Scene.of(Solid, SolidParams(paint=ColorPaint(color="#ffffff"))),
    ),
    Preset(
        "rainbow",
        "Rainbow",
        "A rainbow sliding along the strip.",
        Scene.of(Flow, FlowParams(palette="rainbow", speed=1, spread=1)),
    ),
    Preset(
        "crossfade",
        "Crossfade",
        "The whole strip fading through the rainbow together.",
        Scene.of(Flow, FlowParams(palette="rainbow", speed=1, spread=0)),
    ),
    Preset(
        "scanner",
        "Scanner",
        "A red eye sweeping back and forth.",
        Scene.of(Scanner, ScannerParams(paint=ColorPaint(color="#ff0000"))),
    ),
    Preset(
        "colorful-scanner",
        "Colorful Scanner",
        "A rainbow eye sweeping back and forth.",
        Scene.of(Scanner, ScannerParams(paint=PalettePaint(palette="rainbow"))),
    ),
    Preset(
        "breathe",
        "Breathe",
        "A slow, calm pulse.",
        Scene.of(Breathe, BreatheParams(paint=ColorPaint(color="#4f7cff"))),
    ),
    Preset(
        "sunrise",
        "Sunrise",
        "Twenty minutes from ember to daylight. Pairs well with a morning schedule.",
        Scene.of(Sunrise, SunriseParams(minutes=20)),
    ),
)

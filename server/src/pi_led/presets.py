"""Named scenes the web remote offers as one-tap buttons.

Every light show from the original project is here under its old name, so none is lost now that
several of them share one effect with different paint.
"""

from dataclasses import dataclass

from pi_led.effects.aurora import Aurora, AuroraParams
from pi_led.effects.base import NoParams
from pi_led.effects.breathe import Breathe, BreatheParams
from pi_led.effects.chase import Chase, ChaseParams
from pi_led.effects.comet import Comet, CometParams
from pi_led.effects.confetti import Confetti, ConfettiParams
from pi_led.effects.energy import Energy
from pi_led.effects.fill import Fill, FillParams
from pi_led.effects.fire import Fire, FireParams
from pi_led.effects.flow import Flow, FlowParams
from pi_led.effects.lightning import Lightning, LightningParams
from pi_led.effects.ocean import Ocean, OceanParams
from pi_led.effects.paint import ColorPaint, PalettePaint
from pi_led.effects.plasma import Plasma, PlasmaParams
from pi_led.effects.pulse import Pulse, PulseParams
from pi_led.effects.scanner import Scanner, ScannerParams
from pi_led.effects.scroll import Scroll, ScrollParams
from pi_led.effects.showcase import Showcase, ShowcaseParams
from pi_led.effects.signal import Signal, SignalParams
from pi_led.effects.solid import Solid, SolidParams
from pi_led.effects.spectrum import Spectrum
from pi_led.effects.sunrise import Sunrise, SunriseParams
from pi_led.effects.twinkle import Twinkle, TwinkleParams
from pi_led.effects.wipe import Wipe, WipeParams
from pi_led.scene import Scene


@dataclass(frozen=True)
class Preset:
    id: str
    name: str
    description: str
    scene: Scene


RAINBOW = PalettePaint(palette="rainbow")

PRESETS: tuple[Preset, ...] = (
    Preset(
        "show-off",
        "Show Off",
        "A tour of the classic light shows, one after another.",
        Scene.of(Showcase, ShowcaseParams()),
    ),
    Preset(
        "crossfade",
        "Crossfade",
        "The whole strip fading slowly through the rainbow together.",
        Scene.of(Flow, FlowParams(palette="rainbow", speed=0.5, spread=0)),
    ),
    Preset(
        "rainbow",
        "Rainbow",
        "A rainbow sliding along the strip.",
        Scene.of(Flow, FlowParams(palette="rainbow", speed=0.5, spread=1)),
    ),
    Preset(
        "police",
        "Police",
        "The whole strip switching between red and blue, like a police car's lights.",
        Scene.of(
            Pulse,
            PulseParams(
                paint=PalettePaint(palette="police"),
                fade_in_seconds=0,
                hold_seconds=0.5,
                fade_out_seconds=0,
                color_step=0.5,
            ),
        ),
    ),
    Preset(
        "color-fade",
        "Color Fade",
        "Fades in and out of random colours.",
        Scene.of(
            Pulse,
            PulseParams(
                paint=RAINBOW, fade_in_seconds=3, hold_seconds=0.05, fade_out_seconds=1.5, pause_seconds=1
            ),
        ),
    ),
    Preset(
        "color-flash",
        "Color Flash",
        "Flashes a new random colour every second.",
        Scene.of(Pulse, PulseParams(paint=RAINBOW, fade_in_seconds=0, hold_seconds=1, fade_out_seconds=0)),
    ),
    Preset(
        "set-color",
        "Set Color",
        "One steady colour.",
        Scene.of(Solid, SolidParams(paint=ColorPaint(color="#ffffff"))),
    ),
    Preset(
        "color-wipe",
        "Color Wipe",
        "Random colours wiping across the strip, one after another. Soothing.",
        Scene.of(Wipe, WipeParams(palette="rainbow")),
    ),
    Preset(
        "random-color-fill",
        "Random Color Fill",
        "LEDs change to random colours one at a time until the strip is a shifting mosaic.",
        Scene.of(Fill, FillParams(palette="rainbow", changes_per_second=20)),
    ),
    Preset(
        "twinkle",
        "Twinkle",
        "White stars twinkling at random.",
        Scene.of(Twinkle, TwinkleParams(paint=ColorPaint(color="#ffffff"))),
    ),
    Preset(
        "random-twinkle",
        "Random Twinkle",
        "Stars twinkling at random, each a different colour.",
        Scene.of(Twinkle, TwinkleParams(paint=RAINBOW)),
    ),
    Preset(
        "strobe",
        "Strobe",
        "A fast white strobe. Not for anyone sensitive to flashing lights.",
        Scene.of(
            Pulse,
            PulseParams(
                paint=ColorPaint(color="#ffffff"),
                fade_in_seconds=0,
                hold_seconds=0.05,
                fade_out_seconds=0,
                pause_seconds=0.05,
            ),
        ),
    ),
    Preset(
        "scanner",
        "Scanner",
        "A red eye sweeping back and forth.",
        Scene.of(Scanner, ScannerParams(paint=ColorPaint(color="#ff0000"), speed=0.5, width=20)),
    ),
    Preset(
        "colorful-scanner",
        "Colorful Scanner",
        "A rainbow eye sweeping back and forth.",
        Scene.of(Scanner, ScannerParams(paint=RAINBOW, speed=0.5, width=20)),
    ),
    Preset(
        "theater-lights",
        "Theater Lights",
        "Warm marquee lights chasing along the strip.",
        Scene.of(Chase, ChaseParams(paint=ColorPaint(color="#ff6400"))),
    ),
    Preset(
        "rainbow-theater-lights",
        "Rainbow Theater Lights",
        "Marquee lights chasing along the strip through a slowly drifting rainbow.",
        Scene.of(Chase, ChaseParams(paint=RAINBOW)),
    ),
    Preset(
        "wake-up",
        "Wake Up",
        "Brightens to warm orange over forty minutes, then stays on. Pairs well with a morning schedule.",
        Scene.of(Signal, SignalParams(color="#ff6400", fade_in_seconds=2400, stay_lit=True)),
    ),
    Preset(
        "siren",
        "Siren",
        "A red light swelling and dropping, over and over.",
        Scene.of(
            Pulse,
            PulseParams(
                paint=ColorPaint(color="#ff0000"), fade_in_seconds=2, hold_seconds=0.05, fade_out_seconds=0.6
            ),
        ),
    ),
    Preset(
        "listening",
        "Listening",
        "Fades up to purple and stays, to show a voice assistant is waiting for a command.",
        Scene.of(Signal, SignalParams(color="#ff00ff", fade_in_seconds=1, stay_lit=True)),
    ),
    Preset(
        "not-listening",
        "Not Listening",
        "Fades from blue to dark, to show a voice assistant has stopped listening.",
        Scene.of(Signal, SignalParams(color="#0000ff", fade_in_seconds=0, fade_out_seconds=1.5)),
    ),
    Preset(
        "notify",
        "Notify",
        "Swells a few times to get your attention, then goes dark.",
        Scene.of(
            Signal,
            SignalParams(
                color="#f53242", pulses=4, fade_in_seconds=0.8, fade_out_seconds=0.8, pause_seconds=0.3
            ),
        ),
    ),
    Preset(
        "boot-up",
        "Boot Up",
        "Glows pink for a few seconds, then fades away. A sign the lights have started up.",
        Scene.of(
            Signal, SignalParams(color="#f53242", fade_in_seconds=1.5, hold_seconds=4, fade_out_seconds=1.5)
        ),
    ),
    Preset(
        "scroll-visualizer",
        "Scroll Visualizer",
        "The sound's colour scrolling out from the middle. Needs a listener streaming sound from the remote.",
        Scene.of(Scroll, ScrollParams()),
    ),
    Preset(
        "energy-visualizer",
        "Energy Visualizer",
        "Light spreading from the middle as the music gets louder. Needs a listener streaming sound.",
        Scene.of(Energy, NoParams()),
    ),
    Preset(
        "spectrum-visualizer",
        "Spectrum Visualizer",
        "Bass to treble laid out from the middle to the ends. Needs a listener streaming sound.",
        Scene.of(Spectrum, NoParams()),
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
    Preset(
        "aurora",
        "Aurora",
        "Northern lights drifting slowly across the strip.",
        Scene.of(Aurora, AuroraParams(palette="aurora")),
    ),
    Preset(
        "fire",
        "Fire",
        "Two fires burning in from either end of the strip.",
        Scene.of(Fire, FireParams(palette="fire")),
    ),
    Preset(
        "ocean",
        "Ocean",
        "Waves rolling along the strip.",
        Scene.of(Ocean, OceanParams(palette="ocean")),
    ),
    Preset(
        "comet",
        "Comet",
        "An icy comet racing round the strip.",
        Scene.of(Comet, CometParams(paint=ColorPaint(color="#8fd8ff"))),
    ),
    Preset(
        "confetti",
        "Confetti",
        "Colourful specks popping up everywhere and fading.",
        Scene.of(Confetti, ConfettiParams(palette="rainbow")),
    ),
    Preset(
        "plasma",
        "Plasma",
        "Neon waves merging and drifting.",
        Scene.of(Plasma, PlasmaParams(palette="vaporwave")),
    ),
    Preset(
        "lightning",
        "Lightning",
        "A dark storm with lightning striking now and then.",
        Scene.of(Lightning, LightningParams()),
    ),
    Preset(
        "candy-cane",
        "Candy Cane",
        "Red and white stripes moving slowly along the strip.",
        Scene.of(Flow, FlowParams(palette="candy_cane", speed=0.3, spread=4)),
    ),
)

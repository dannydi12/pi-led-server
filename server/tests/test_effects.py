"""The contract every effect keeps, and the presets that must never go missing."""

import numpy as np
import pytest

from pi_led.audio import BAND_COUNT, AudioFeed
from pi_led.effects import EFFECTS
from pi_led.effects.base import EffectContext
from pi_led.presets import PRESETS, Preset
from pi_led.scene import Scene

FRAME_TIMES = (*np.arange(0, 3, 0.02), 61.0, 100_000.0)
"""Three seconds of frames at the engine's rate, so stateful effects get going, then two jumps ahead."""

ORIGINAL_SHOWS = (
    "Show Off",
    "Crossfade",
    "Rainbow",
    "Police",
    "Color Fade",
    "Color Flash",
    "Set Color",
    "Color Wipe",
    "Random Color Fill",
    "Twinkle",
    "Random Twinkle",
    "Strobe",
    "Scanner",
    "Colorful Scanner",
    "Theater Lights",
    "Rainbow Theater Lights",
    "Wake Up",
    "Siren",
    "Listening",
    "Not Listening",
    "Notify",
    "Boot Up",
    "Scroll Visualizer",
    "Energy Visualizer",
    "Spectrum Visualizer",
)
"""Every light show the original project had, by the name its users knew it by."""


def _context(led_count: int, audio: AudioFeed) -> EffectContext:
    return EffectContext(led_count=led_count, rng=np.random.default_rng(0), audio=audio)


@pytest.mark.parametrize("effect_id", list(EFFECTS))
@pytest.mark.parametrize("led_count", [150, 31])
@pytest.mark.parametrize("with_sound", [False, True], ids=["silence", "sound"])
def test_every_effect_renders_whole_frames_within_range(
    effect_id: str, led_count: int, with_sound: bool
) -> None:
    audio = AudioFeed()
    effect_class = EFFECTS[effect_id]
    effect = effect_class(effect_class.Params(), _context(led_count, audio))
    sound = np.random.default_rng(1)
    for t in FRAME_TIMES:
        if with_sound:
            audio.update(sound.random(BAND_COUNT))
        frame = effect.render(t)
        assert frame.shape == (led_count, 3)
        assert frame.dtype == np.float64
        assert np.isfinite(frame).all()
        assert frame.min() >= 0
        assert frame.max() <= 1


@pytest.mark.parametrize("preset", PRESETS, ids=[preset.id for preset in PRESETS])
def test_every_preset_scene_validates_and_renders(preset: Preset) -> None:
    scene = Scene.model_validate(preset.scene.model_dump(mode="json"))
    effect = scene.build(_context(150, AudioFeed()))
    assert effect.render(1.0).shape == (150, 3)


def test_every_original_light_show_is_still_a_preset() -> None:
    preset_names = {preset.name for preset in PRESETS}
    missing = [name for name in ORIGINAL_SHOWS if name not in preset_names]
    assert missing == []


def test_preset_ids_are_unique() -> None:
    ids = [preset.id for preset in PRESETS]
    assert len(ids) == len(set(ids))

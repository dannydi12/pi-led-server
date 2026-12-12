"""Draws frames to the strip at a steady rate, on a thread of its own.

The API thread tells the engine what to show; the render thread reads that under a lock once per
frame. Changing scene crossfades from the old effect to the new one, and turning the power off or
on fades the whole strip, so nothing ever jumps.
"""

import threading
import time
from dataclasses import dataclass

import numpy as np

from pi_led.audio import AudioFeed
from pi_led.color import Frame
from pi_led.effects import Effect, EffectParams
from pi_led.effects.base import EffectContext
from pi_led.output import Pixels, estimate_milliamps, to_pixels
from pi_led.scene import Scene
from pi_led.strips import Strip

FRAMES_PER_SECOND = 50
"""A 150-LED strip takes about 5 ms to update, so 50 frames a second leaves the Pi 2 plenty of headroom."""

CROSSFADE_SECONDS = 0.8
"""How long a change of scene, or turning on and off, takes to fade."""


@dataclass
class _Running:
    effect: Effect[EffectParams]
    started_at: float


class Engine:
    def __init__(
        self,
        strip: Strip,
        *,
        led_count: int,
        max_milliamps: int,
        audio: AudioFeed,
        scene: Scene,
        power: bool,
        brightness: float,
    ) -> None:
        self._strip = strip
        self._led_count = led_count
        self._max_milliamps = max_milliamps
        self._audio = audio
        self._lock = threading.Lock()
        now = time.monotonic()
        self._current = _Running(scene.build(self._new_context()), now)
        self._previous: _Running | None = None
        self._crossfade_started_at = now
        self._power = power
        self._level = 1.0 if power else 0.0
        """How far the power fade has got: 0 is dark, 1 is fully on."""
        self._brightness = brightness
        self._pixels: Pixels = np.zeros((led_count, 3), dtype=np.uint8)
        self._stopped = threading.Event()
        self._thread = threading.Thread(target=self._run, name="render", daemon=True)

    def start(self) -> None:
        self._thread.start()

    def stop(self) -> None:
        """Stop drawing and blank the strip, so it doesn't freeze on the last frame."""
        self._stopped.set()
        self._thread.join()
        self._strip.show(np.zeros_like(self._pixels))

    def show(self, scene: Scene) -> None:
        effect = scene.build(self._new_context())
        with self._lock:
            now = time.monotonic()
            self._previous = self._current
            self._current = _Running(effect, now)
            self._crossfade_started_at = now

    def set_power(self, power: bool) -> None:
        with self._lock:
            self._power = power

    def set_brightness(self, brightness: float) -> None:
        with self._lock:
            self._brightness = brightness

    def pixels(self) -> Pixels:
        """The last frame sent to the strip, for the web remote's live preview."""
        with self._lock:
            return self._pixels

    def estimated_milliamps(self) -> float:
        return estimate_milliamps(self.pixels() / 255)

    def _new_context(self) -> EffectContext:
        # Each effect gets its own random generator: effects are built on the API thread and
        # rendered on this one, and a numpy Generator isn't safe to share between threads.
        return EffectContext(led_count=self._led_count, rng=np.random.default_rng(), audio=self._audio)

    def _run(self) -> None:
        frame_seconds = 1 / FRAMES_PER_SECOND
        next_frame = time.monotonic()
        while not self._stopped.is_set():
            pixels = self._render(frame_seconds)
            self._strip.show(pixels)
            with self._lock:
                self._pixels = pixels
            next_frame += frame_seconds
            delay = next_frame - time.monotonic()
            if delay < 0:
                # Running behind: drop the missed frames rather than rushing to catch up.
                next_frame = time.monotonic()
                continue
            self._stopped.wait(delay)

    def _render(self, frame_seconds: float) -> Pixels:
        with self._lock:
            # Read the clock under the lock, so a scene that `show` just started is never in the future.
            now = time.monotonic()
            current, previous = self._current, self._previous
            crossfade = min((now - self._crossfade_started_at) / CROSSFADE_SECONDS, 1)
            if crossfade >= 1:
                self._previous = None
            step = frame_seconds / CROSSFADE_SECONDS
            self._level = min(self._level + step, 1) if self._power else max(self._level - step, 0)
            level, brightness = self._level, self._brightness

        frame: Frame = current.effect.render(now - current.started_at)
        if previous is not None and crossfade < 1:
            frame = previous.effect.render(now - previous.started_at) * (1 - crossfade) + frame * crossfade
        return to_pixels(frame, brightness * level, self._max_milliamps)

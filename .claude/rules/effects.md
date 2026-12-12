# Writing an effect

An effect is a module in `server/src/pi_led/effects/` with a `Params` model and an `Effect`
subclass decorated with `@register`, imported in `effects/__init__.py`.

- **Render from time.** `render(t)` returns the whole frame `t` seconds after the effect started:
  shape `(led_count, 3)`, float64, sRGB from 0 to 1. Never sleep, loop or keep a frame counter;
  speed comes from multiplying `t`. An effect that needs state (twinkles, fire) advances it from
  the time since its previous call.
- **Don't handle brightness, gamma or power.** The output stage does that for every effect.
  Render at full intensity.
- **Paint, don't hard-code colours.** A motion that works in one colour or many takes
  `paint: Paint`. A motion made for gradients takes `palette: PaletteChoice`. A new colour scheme
  is a new entry in `PALETTES`, not a new effect.
- **Settings are the `Params` model.** Every field has a default, a range (`ge`/`le`) and a
  `description` the remote shows as help text. Use the shared `Speed`, `PaletteChoice` and `Paint`
  types. Name fields for what they do to the light (`width`, `spread`, `minutes`).
- **Randomness comes from `self.rng`,** never `random` or `np.random` directly, so tests can seed
  it.
- **Use numpy across the strip,** not Python loops over LEDs: the Pi 2 has about 20 ms per frame.
- **Give it a preset.** Add at least one `Preset` in `presets.py` so it appears as a one-tap
  button, and check it in the simulator's live preview before calling it done.

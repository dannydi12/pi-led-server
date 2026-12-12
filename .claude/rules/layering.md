# Where code goes

- `effects/` holds one module per effect: its `Params` model and its `render`. An effect only
  reads its params, its `EffectContext` and the time it's given. It never touches the engine, the
  API or saved state.
- `palettes.py` and `color.py` own colour: every palette is data in `PALETTES`, every blend goes
  through `color.mix`.
- `engine.py` owns the render thread and the strip. `output.py` owns brightness, gamma and the
  power limit. Nothing else writes to the strip.
- `lights.py` is the one place that changes what's showing: it tells the engine and saves state.
  API routes call `Lights`; they don't call the engine's setters or the store themselves.
- `api/` holds HTTP and WebSocket routes only: read the request, call a service, return a
  response model. No business logic, no file access.
- `presets.py` lists named scenes as data, built with `Scene.of` so they're type-checked.
- `web/src/` is the remote: `api/` (the generated client), `features/<area>/` for each screen,
  and `components/` only for pieces used by more than one feature.
- Types live in the file that uses them; a shared module only when several files need them.

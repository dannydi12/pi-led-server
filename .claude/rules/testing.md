# When to write a test

The default for a change is no new test: strict typing, review and trying it in the simulator
carry it. Add one when it clears this bar, and say which point it meets.

## Write a test when

- **It protects hardware or the user's home:** the power limit in `output.py`, schedules firing
  at the right time (and not at the wrong one), auth on every route.
- **One owner has many callers:** the effect contract (every registered effect renders a frame of
  the right shape and range), `Scene` validation, palette sampling.
- **The compiler can't check it:** the saved state file round-tripping, settings parsed from
  environment strings.

## Don't write one for

- Wiring a reviewer can see, a constant's value, or re-checking FastAPI, pydantic or React.
- Every effect's exact pixels. The shared contract test covers them; look at a new effect in the
  simulator's live preview instead.

## What a kept test looks like

- It asserts what a caller sees (the API response, the pixels out), not internals.
- It's at the cheapest layer: plain `pytest` functions for logic, FastAPI's `TestClient` with
  the simulator driver for the API.
- It extends the existing file or uses `pytest.mark.parametrize` before adding a new file.
- It's deterministic: effects get a seeded `np.random.default_rng(0)`, times are passed in.

# Type safety

pyright runs in strict mode on `server/` and `tsc --strict` on `web/`; both must pass with zero
errors and zero warnings. Fix a wrong type where it comes from; never work around it where it's
used.

- **No suppressions.** No `# type: ignore`, `# pyright: ignore`, `// @ts-ignore`,
  `// @ts-expect-error`, `eslint-disable` or `noqa`. A lint exception that is genuinely right
  (a library's camelCase names, an import that must be deferred) goes in the tool's config for
  that one file, with a comment saying why.
- **No `Any` or `as`.** No `typing.Any`, `cast()`, `as unknown as`, `as SomeType`, or `!` to
  silence a nullable. Narrow with `isinstance`, `match` or a type guard.
- **Untyped libraries get stubs**, in `server/typings/`, covering what we call (see
  `rpi_ws281x`).
- **API types are generated.** The web remote never declares a request or response shape by hand:
  `npm run api` regenerates `web/src/api/schema.ts` from the server's OpenAPI document. If a
  generated type is wrong, fix the server's model.
- **pydantic models are the boundary.** Every request body, saved file and setting is a pydantic
  model with `extra="forbid"`; everything inside the server works with those typed objects, never
  raw dicts.
- **numpy arrays carry their dtype** (`NDArray[np.float64]`, `NDArray[np.uint8]`). Frames are
  float64 from 0 to 1; only `output.to_pixels` produces bytes.

# Naming

Use the full, plain-English name: `led_count`, `brightness`, `palette`, never `n`, `br` or `pal`.
No one- or two-letter variables outside tiny lambdas and maths where the letter is the standard
symbol (`t` for an effect's time in seconds).

- Name a thing for what it is in the domain: an effect is an `effect`, a named scene is a
  `preset`, the strip's colours for one moment are a `frame`, the bytes sent to it are `pixels`.
- An injected dependency is named after its class: `lights`, `engine`, `audio`.
- A function that raises instead of returning nothing says so: `_require_schedule`.
- Units go in names when they aren't obvious: `seconds_per_sweep`, `max_milliamps`, `kelvin`.
- No words left over from how the code was built (new, v2, temp, legacy, old).

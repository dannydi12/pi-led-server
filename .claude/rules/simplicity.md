# Simplicity

The code is read far more often than it is written, by someone who wasn't there when it was
written. Write the simplest code that does what was asked today: the fewest concepts, branches,
moving parts and places to look.

## What to delete

**Guards for states that can't happen.** Don't re-check what a pydantic model, a `Literal`, an
enum or the type checker already guarantees, and don't null-check a value that is never `None`
(fix its type instead). No backstops that quietly repair impossible data (`or 0`, `?? '#000000'`,
a default effect when the id is unknown): raise, and let the error surface. If you're writing
"just in case", "to be safe" or "defensive", delete the code that comment explains.

**Choreography for races nobody will hit.** Two phones pressing different presets in the same
instant may show either one. No retries, queues or locks beyond the engine's single lock.

**A second copy of state someone else owns.** `Lights` owns what the strip shows and the saved
state; the web remote reads it from `GET /api/state` and never keeps its own copy to sync.

**Generality nobody asked for.** Build for the strip and the features that exist. No plugin
system, no second driver "for later", no abstraction with one caller. If a UI detail needs
complicated code, say so and offer a simpler design.

## How to write what's left

**One path for every case.** Normalise input where it enters (the `Scene` model validates and
fills in an effect's settings once), so everything downstream has one shape.

**Use what the stack already does.** pydantic for validation and serialisation, numpy for
per-LED maths, FastAPI's dependencies for auth, React Query for server state. Look before
writing a helper.

**Shapes that read top to bottom.** No nested ternaries (in Python or TypeScript): use `if`,
early returns or `match`. No casts or conversions whose only job is to satisfy the type checker:
fix the type at its source.

## Rearranging is not simplifying

Turning `if`s into a lookup table or a function into a class keeps every case. Simplifying
removes cases, concepts, states or places. Count what you deleted.

## Before you finish

For each branch, guard, try/except, fallback, helper and comment in the diff, ask what breaks
without it. If the answer is "nothing that can happen", delete it. When the honest answer is a
product question, ask it instead of coding around it.

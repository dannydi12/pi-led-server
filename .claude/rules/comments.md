# Code comments

A comment is for someone reading the code as it stands, who never saw the conversation or the
code it replaced. Most lines need none; the hard parts (colour maths, the render loop's timing, a
hardware quirk) need one that explains them.

- **Describe the present.** Say what the code is and why it's this way, never how it got here:
  no "replaces", "ported from", "unlike the old", "now". Don't recount the bug you hit; state the
  rule the code keeps.
- **Explain the domain, not the wiring.** Worth writing: what a setting means for the light, why
  a constant has its value, what a unit is. Not worth writing: imports, callers, or the next ten
  lines retold in prose.
- **Only what you know.** No "probably" or "verify later" in shipped code. Work deliberately left
  unbuilt gets a `TODO:` saying what's missing.
- **Short and meaningful.** A sentence or two. Module and class docstrings say what the thing is
  for; attribute docstrings (`"""…"""` under the field) give a setting's meaning and units.
- **Leave existing comments alone** unless your change makes them wrong; then correct them.

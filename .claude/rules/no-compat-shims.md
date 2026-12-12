# No compatibility shims

Don't keep old shapes alive in code: no aliases, fallbacks for old data, dual reads, "accept the
old field too", or old API routes kept working beside new ones. Change the data once, update every
caller, and move on, so the code never carries the history of what used to be.

That includes the saved state file: if its shape changes, change `SavedState` and write the
conversion as a one-off step in the deploy, not a reader that accepts both shapes.

If backwards compatibility really is unavoidable, it's the user's call, not yours: list each shim
with why it's needed and when it can go, and ask.

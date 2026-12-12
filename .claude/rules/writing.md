# How to write

Everything you write is read by a person: replies, PR titles and descriptions, commit messages,
comments, test names and error messages. Write it the way a colleague would say it out loud, in
full sentences with ordinary grammar.

- **Say what happened, with a verb:** add, fix, stop, show, remove. Not "X is on".
- **Use the verb that says exactly what happens.** Vague verbs (handles, manages, keeps) hide the
  action.
- **Don't stack nouns.** "the scene's effect's params' schema" becomes "the JSON schema for the
  effect's settings".
- **Use words the reader already knows,** and give the context that makes a sentence make sense.
- **Keep the small words** (the, of, so, because).
- **Error messages tell the user what to do:** "Sign in with the API token", not "401".

PR titles and commit subjects start with a verb and say what the change does.

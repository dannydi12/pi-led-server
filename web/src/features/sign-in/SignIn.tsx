import { useId, useState } from "react";
import { useSignIn } from "../../api/queries";
import { MutationError } from "../../components/States";

/** Asks for the API token once; the server answers with a session cookie the browser keeps. */
export function SignIn() {
  const [token, setToken] = useState("");
  const signIn = useSignIn();
  const tokenId = useId();

  return (
    <main className="flex min-h-dvh items-center justify-center p-6">
      <form
        className="w-full max-w-sm"
        onSubmit={(event) => {
          event.preventDefault();
          signIn.mutate(token.trim());
        }}
      >
        <div aria-hidden className="mb-10 flex justify-center gap-2.5">
          {["bg-glow", "bg-ink-muted", "bg-glow", "bg-ink-faint", "bg-glow"].map((color, index) => (
            <span
              key={index}
              className={`size-2.5 rounded-full ${color} shadow-[0_0_16px] shadow-glow-soft`}
            />
          ))}
        </div>
        <h1 className="text-center text-2xl font-semibold tracking-tight">Sign in to your lights</h1>
        <p className="mt-2 text-center text-sm text-ink-muted">
          Enter the API token from the Pi's settings. This browser stays signed in afterwards.
        </p>
        <label htmlFor={tokenId} className="mt-8 block text-sm font-medium">
          API token
        </label>
        <input
          id={tokenId}
          type="password"
          autoComplete="current-password"
          autoFocus
          required
          value={token}
          onChange={(event) => {
            setToken(event.currentTarget.value);
          }}
          className="mt-2 w-full rounded-xl border border-line-strong bg-panel px-4 py-3 text-ink placeholder:text-ink-faint focus:border-glow focus:outline-none"
        />
        <div className="mt-3 min-h-5">
          <MutationError error={signIn.error} />
        </div>
        <button
          type="submit"
          disabled={signIn.isPending || token.trim() === ""}
          className="mt-3 w-full rounded-xl bg-glow px-4 py-3 font-semibold text-on-glow shadow-[0_0_32px] shadow-glow-soft transition-opacity disabled:opacity-40"
        >
          {signIn.isPending ? "Signing in…" : "Sign in"}
        </button>
      </form>
    </main>
  );
}

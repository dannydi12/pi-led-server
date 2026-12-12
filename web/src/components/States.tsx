import type { ReactNode } from "react";

/** Shown while a screen's data is on its way. */
export function Loading({ label }: { label: string }) {
  return (
    <div role="status" className="flex items-center justify-center gap-3 py-16 text-sm text-ink-muted">
      <span className="size-2 animate-pulse rounded-full bg-glow shadow-[0_0_12px] shadow-glow" />
      {label}
    </div>
  );
}

/** Shown when a request failed, with the server's message and a way to try again. */
export function ErrorNotice({
  title,
  error,
  onRetry,
}: {
  title: string;
  error: Error;
  onRetry?: () => void;
}) {
  return (
    <div role="alert" className="rounded-2xl border border-danger/30 bg-danger-soft p-4 text-sm">
      <p className="font-medium text-danger">{title}</p>
      <p className="mt-1 text-ink-muted">{error.message}</p>
      {onRetry !== undefined && (
        <button
          type="button"
          onClick={onRetry}
          className="mt-3 rounded-full border border-line-strong px-4 py-1.5 text-ink hover:bg-panel-raised"
        >
          Try again
        </button>
      )}
    </div>
  );
}

/** Shown when a list has nothing in it yet. */
export function EmptyNotice({ title, children }: { title: string; children?: ReactNode }) {
  return (
    <div className="rounded-2xl border border-dashed border-line-strong px-5 py-10 text-center">
      <p className="font-medium text-ink">{title}</p>
      {children !== undefined && <div className="mt-2 text-sm text-ink-muted">{children}</div>}
    </div>
  );
}

/** A failed change, shown beside the control that made it. */
export function MutationError({ error }: { error: Error | null }) {
  if (error === null) {
    return null;
  }
  return (
    <p role="alert" className="text-sm text-danger">
      {error.message}
    </p>
  );
}

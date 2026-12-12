import { useRef, useState } from "react";

/** How long the user pauses before a change is sent, so dragging a slider sends one request. */
const SEND_AFTER_MILLISECONDS = 200;

/**
 * A value the user changes faster than the server should hear about it, like a slider being
 * dragged. Shows their latest choice straight away and sends it once they pause; after that the
 * server's value shows again, so a failed change falls back to what the strip really shows.
 */
export function useLiveEdit<Value>(
  saved: Value,
  save: (value: Value, options: { onSettled: () => void }) => void,
): [Value, (value: Value) => void] {
  const [editing, setEditing] = useState<{ value: Value } | null>(null);
  const timer = useRef<number | undefined>(undefined);

  function change(value: Value) {
    const edit = { value };
    setEditing(edit);
    window.clearTimeout(timer.current);
    timer.current = window.setTimeout(() => {
      save(value, {
        onSettled: () => {
          setEditing((current) => (current === edit ? null : current));
        },
      });
    }, SEND_AFTER_MILLISECONDS);
  }

  return [editing === null ? saved : editing.value, change];
}

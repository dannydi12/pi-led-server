/** An on/off toggle. */
export function Switch({
  checked,
  onChange,
  label,
  disabled = false,
}: {
  checked: boolean;
  onChange: (checked: boolean) => void;
  label: string;
  disabled?: boolean;
}) {
  return (
    <button
      type="button"
      role="switch"
      aria-checked={checked}
      aria-label={label}
      disabled={disabled}
      onClick={() => {
        onChange(!checked);
      }}
      className="relative h-8 w-14 shrink-0 rounded-full border border-line-strong bg-panel-raised transition-colors disabled:opacity-50 aria-checked:border-glow aria-checked:bg-glow"
    >
      <span
        className={`absolute top-1 left-1 size-5.5 rounded-full transition-transform ${checked ? "translate-x-6 bg-on-glow" : "bg-ink-muted"}`}
      />
    </button>
  );
}

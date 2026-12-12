declare module "react" {
  interface CSSProperties {
    /** How far along a `.slider` its value is, as a CSS percentage (see index.css). */
    "--fill"?: string;
  }
}

/** A range input whose track fills up to the thumb. */
export function Slider({
  value,
  minimum,
  maximum,
  step,
  onChange,
  label,
}: {
  value: number;
  minimum: number;
  maximum: number;
  step: number;
  onChange: (value: number) => void;
  label: string;
}) {
  const fill = ((value - minimum) / (maximum - minimum)) * 100;
  return (
    <input
      type="range"
      className="slider"
      aria-label={label}
      min={minimum}
      max={maximum}
      step={step}
      value={value}
      style={{ "--fill": `${String(fill)}%` }}
      onChange={(event) => {
        onChange(event.currentTarget.valueAsNumber);
      }}
    />
  );
}

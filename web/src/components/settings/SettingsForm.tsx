import { useId, useMemo, type ReactNode } from "react";
import type { Effect, Palette, Params } from "../../api/client";
import { usePalettes } from "../../api/queries";
import { PaletteSwatch } from "../PaletteSwatch";
import { Slider } from "../Slider";
import { ErrorNotice, Loading } from "../States";
import { Switch } from "../Switch";
import {
  booleanAt,
  labelFor,
  numberAt,
  paintAt,
  settingFields,
  stringAt,
  type Paint,
  type SettingField,
} from "./fields";

/** A control for each of an effect's settings, built from its `params_schema`. */
export function SettingsForm({
  effect,
  values,
  onChange,
}: {
  effect: Effect;
  values: Params;
  onChange: (values: Params) => void;
}) {
  const palettes = usePalettes();
  const fields = useMemo(
    () =>
      palettes.data === undefined
        ? []
        : settingFields(effect.params_schema, new Set(palettes.data.map((palette) => palette.id))),
    [effect.params_schema, palettes.data],
  );

  if (palettes.isPending) {
    return <Loading label="Loading settings" />;
  }
  if (palettes.isError) {
    return (
      <ErrorNotice
        title="The palettes didn't load"
        error={palettes.error}
        onRetry={() => void palettes.refetch()}
      />
    );
  }
  if (fields.length === 0) {
    return <p className="text-sm text-ink-muted">{effect.name} has no settings to change.</p>;
  }
  const palettesById = new Map(palettes.data.map((palette) => [palette.id, palette]));
  return (
    <div className="space-y-6">
      {fields.map((field) => (
        <SettingControl
          key={field.key}
          field={field}
          values={values}
          palettesById={palettesById}
          onChange={(value) => {
            onChange({ ...values, [field.key]: value });
          }}
        />
      ))}
    </div>
  );
}

type PalettesById = ReadonlyMap<string, Palette>;

function SettingControl({
  field,
  values,
  palettesById,
  onChange,
}: {
  field: SettingField;
  values: Params;
  palettesById: PalettesById;
  onChange: (value: unknown) => void;
}) {
  const id = useId();
  switch (field.kind) {
    case "number": {
      const value = numberAt(values, field.key);
      return (
        <FieldFrame id={id} field={field} value={formatNumber(value, field.step)}>
          <Slider
            label={field.label}
            value={value}
            minimum={field.minimum}
            maximum={field.maximum}
            step={field.step}
            onChange={onChange}
          />
        </FieldFrame>
      );
    }
    case "choice":
      return (
        <FieldFrame id={id} field={field}>
          <select
            id={id}
            value={stringAt(values, field.key)}
            onChange={(event) => {
              onChange(event.currentTarget.value);
            }}
            className="w-full rounded-xl border border-line-strong bg-panel-raised px-3 py-3 text-ink"
          >
            {field.options.map((option) => (
              <option key={option} value={option}>
                {labelFor(option)}
              </option>
            ))}
          </select>
        </FieldFrame>
      );
    case "palette":
      return (
        <FieldFrame id={id} field={field}>
          <PalettePicker
            labelledBy={`${id}-label`}
            palettes={field.palettes}
            palettesById={palettesById}
            selected={stringAt(values, field.key)}
            onChange={onChange}
          />
        </FieldFrame>
      );
    case "color":
      return (
        <FieldFrame id={id} field={field}>
          <ColorPicker id={id} color={stringAt(values, field.key)} onChange={onChange} />
        </FieldFrame>
      );
    case "boolean":
      return (
        <div className="flex items-center justify-between gap-4">
          <FieldText field={field} />
          <Switch label={field.label} checked={booleanAt(values, field.key)} onChange={onChange} />
        </div>
      );
    case "paint":
      return (
        <FieldFrame id={id} field={field}>
          <PaintPicker
            id={id}
            paint={paintAt(values, field.key)}
            palettes={field.palettes}
            palettesById={palettesById}
            onChange={onChange}
          />
        </FieldFrame>
      );
    case "unsupported":
      return (
        <FieldFrame id={id} field={field}>
          <p className="text-sm text-ink-faint">This setting can't be changed from the remote.</p>
        </FieldFrame>
      );
  }
}

/** A setting's label, its control and its help text. The label's id is `${id}-label`. */
function FieldFrame({
  id,
  field,
  value,
  children,
}: {
  id: string;
  field: SettingField;
  value?: string;
  children: ReactNode;
}) {
  return (
    <div>
      <div className="flex items-baseline justify-between gap-4">
        <label id={`${id}-label`} htmlFor={id} className="text-sm font-medium text-ink">
          {field.label}
        </label>
        {value !== undefined && <span className="text-sm text-glow tabular-nums">{value}</span>}
      </div>
      <div className="mt-2">{children}</div>
      {field.description !== undefined && (
        <p className="mt-1.5 text-xs leading-relaxed text-ink-faint">{field.description}</p>
      )}
    </div>
  );
}

function FieldText({ field }: { field: SettingField }) {
  return (
    <div>
      <p className="text-sm font-medium text-ink">{field.label}</p>
      {field.description !== undefined && (
        <p className="mt-1 text-xs leading-relaxed text-ink-faint">{field.description}</p>
      )}
    </div>
  );
}

/** Shows as many decimal places as the slider's step uses. */
function formatNumber(value: number, step: number): string {
  const decimals = step.toString().split(".")[1]?.length ?? 0;
  return value.toFixed(Math.min(decimals, 2));
}

function PalettePicker({
  labelledBy,
  palettes,
  palettesById,
  selected,
  onChange,
}: {
  labelledBy: string;
  palettes: string[];
  palettesById: PalettesById;
  selected: string;
  onChange: (palette: string) => void;
}) {
  return (
    <div role="radiogroup" aria-labelledby={labelledBy} className="grid grid-cols-3 gap-2 sm:grid-cols-4">
      {palettes.map((paletteId) => {
        const palette = requirePalette(palettesById, paletteId);
        return (
          <button
            key={paletteId}
            type="button"
            role="radio"
            aria-checked={paletteId === selected}
            onClick={() => {
              onChange(paletteId);
            }}
            className="group rounded-xl border border-line bg-panel-raised p-1.5 text-left transition-colors hover:border-line-strong aria-checked:border-glow aria-checked:shadow-[0_0_16px] aria-checked:shadow-glow-soft"
          >
            <PaletteSwatch palette={palette} className="block h-6 rounded-lg" />
            <span className="mt-1 block truncate px-0.5 text-xs text-ink-muted group-aria-checked:text-ink">
              {palette.name}
            </span>
          </button>
        );
      })}
    </div>
  );
}

function requirePalette(palettesById: PalettesById, paletteId: string): Palette {
  const palette = palettesById.get(paletteId);
  if (palette === undefined) {
    throw new Error(`The server listed no palette called ${paletteId}.`);
  }
  return palette;
}

function ColorPicker({
  id,
  color,
  onChange,
}: {
  id: string;
  color: string;
  onChange: (color: string) => void;
}) {
  return (
    <div className="flex items-center gap-3">
      <input
        id={id}
        type="color"
        value={color}
        onChange={(event) => {
          onChange(event.currentTarget.value);
        }}
        className="color-well h-12 w-20 shrink-0 rounded-xl"
        style={{ boxShadow: `0 0 24px ${color}66` }}
      />
      <span className="font-mono text-sm text-ink-muted uppercase">{color}</span>
    </div>
  );
}

function PaintPicker({
  id,
  paint,
  palettes,
  palettesById,
  onChange,
}: {
  id: string;
  paint: Paint;
  palettes: string[];
  palettesById: PalettesById;
  onChange: (paint: Paint) => void;
}) {
  function switchTo(kind: Paint["kind"]) {
    if (kind === paint.kind) {
      return;
    }
    if (paint.kind === "palette") {
      // Start from the palette's first colour, so the strip changes as little as possible.
      const [color] = requirePalette(palettesById, paint.palette).colors;
      if (color === undefined) {
        throw new Error(`The palette ${paint.palette} has no colours.`);
      }
      onChange({ kind: "color", color });
      return;
    }
    const [palette] = palettes;
    if (palette === undefined) {
      throw new Error("This setting offers no palettes.");
    }
    onChange({ kind: "palette", palette });
  }

  return (
    <div className="space-y-3">
      <div
        role="radiogroup"
        aria-labelledby={`${id}-label`}
        className="inline-flex rounded-full border border-line bg-panel p-1"
      >
        <PaintKindButton
          label="One colour"
          checked={paint.kind === "color"}
          onClick={() => {
            switchTo("color");
          }}
        />
        <PaintKindButton
          label="Palette"
          checked={paint.kind === "palette"}
          onClick={() => {
            switchTo("palette");
          }}
        />
      </div>
      {paint.kind === "color" ? (
        <ColorPicker
          id={id}
          color={paint.color}
          onChange={(color) => {
            onChange({ kind: "color", color });
          }}
        />
      ) : (
        <PalettePicker
          labelledBy={`${id}-label`}
          palettes={palettes}
          palettesById={palettesById}
          selected={paint.palette}
          onChange={(palette) => {
            onChange({ kind: "palette", palette });
          }}
        />
      )}
    </div>
  );
}

function PaintKindButton({
  label,
  checked,
  onClick,
}: {
  label: string;
  checked: boolean;
  onClick: () => void;
}) {
  return (
    <button
      type="button"
      role="radio"
      aria-checked={checked}
      onClick={onClick}
      className="rounded-full px-4 py-1.5 text-sm text-ink-muted transition-colors aria-checked:bg-glow aria-checked:text-on-glow"
    >
      {label}
    </button>
  );
}

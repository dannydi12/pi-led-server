import type { Effect, Palette, Preset } from "../../api/client";
import { useEffects, usePalettes, usePresets, useShowScene, useStripState } from "../../api/queries";
import { groupBy } from "../../components/groupBy";
import { paletteGradient } from "../../components/PaletteSwatch";
import { effectOf, isSameScene } from "../../components/scenes";
import { labelFor, paintAt, settingFields, stringAt, withDefaults } from "../../components/settings/fields";
import { EmptyNotice, ErrorNotice, Loading, MutationError } from "../../components/States";

/** One-tap buttons for the named scenes, grouped by the kind of effect they use. */
export function Presets() {
  const presets = usePresets();
  const effects = useEffects();
  const palettes = usePalettes();
  const state = useStripState();
  const showScene = useShowScene();

  if (presets.isPending || effects.isPending || palettes.isPending) {
    return <Loading label="Loading presets" />;
  }
  if (presets.isError) {
    return (
      <ErrorNotice
        title="Couldn't load the presets"
        error={presets.error}
        onRetry={() => void presets.refetch()}
      />
    );
  }
  if (effects.isError) {
    return (
      <ErrorNotice
        title="Couldn't load the effects"
        error={effects.error}
        onRetry={() => void effects.refetch()}
      />
    );
  }
  if (palettes.isError) {
    return (
      <ErrorNotice
        title="Couldn't load the palettes"
        error={palettes.error}
        onRetry={() => void palettes.refetch()}
      />
    );
  }
  if (presets.data.length === 0) {
    return <EmptyNotice title="No presets yet">The server doesn't list any presets.</EmptyNotice>;
  }

  const groups = groupBy(presets.data, (preset) => effectOf(effects.data, preset.scene).category);
  const palettesById = new Map(palettes.data.map((palette) => [palette.id, palette]));
  return (
    <div className="space-y-8">
      <MutationError error={showScene.error} />
      {[...groups].map(([category, categoryPresets]) => (
        <section key={category}>
          <h2 className="mb-3 text-xs font-medium tracking-widest text-ink-faint uppercase">
            {labelFor(category)}
          </h2>
          <div className="grid grid-cols-2 gap-3 sm:grid-cols-3 lg:grid-cols-4">
            {categoryPresets.map((preset) => (
              <PresetButton
                key={preset.id}
                preset={preset}
                effect={effectOf(effects.data, preset.scene)}
                palettesById={palettesById}
                showing={state.data !== undefined && isSameScene(state.data.scene, preset.scene)}
                onShow={() => {
                  showScene.mutate(preset.scene);
                }}
              />
            ))}
          </div>
        </section>
      ))}
    </div>
  );
}

function PresetButton({
  preset,
  effect,
  palettesById,
  showing,
  onShow,
}: {
  preset: Preset;
  effect: Effect;
  palettesById: ReadonlyMap<string, Palette>;
  showing: boolean;
  onShow: () => void;
}) {
  const hint = colorHint(preset, effect, palettesById);
  return (
    <button
      type="button"
      aria-pressed={showing}
      onClick={onShow}
      className="group relative flex min-h-32 flex-col overflow-hidden rounded-2xl border border-line bg-panel p-4 text-left transition-all hover:border-line-strong active:scale-[0.98] aria-pressed:border-glow aria-pressed:shadow-[0_0_24px] aria-pressed:shadow-glow-soft"
    >
      {hint !== undefined && (
        <>
          {/* The preset's colours as a glow behind the card and a bar along its top. */}
          <span
            aria-hidden
            className="absolute -inset-x-4 -top-10 h-16 opacity-40 blur-2xl transition-opacity group-hover:opacity-60"
            style={{ background: hint }}
          />
          <span aria-hidden className="relative block h-1.5 rounded-full" style={{ background: hint }} />
        </>
      )}
      <span className="relative mt-auto pt-6 font-semibold text-ink">{preset.name}</span>
      <span className="relative mt-1 line-clamp-2 text-xs text-ink-muted">{preset.description}</span>
    </button>
  );
}

/** A CSS background hinting at the preset's colours: its first colour, palette or paint setting. */
function colorHint(
  preset: Preset,
  effect: Effect,
  palettesById: ReadonlyMap<string, Palette>,
): string | undefined {
  const params = withDefaults(effect.params_schema, preset.scene.params);
  const paletteGradientOf = (paletteId: string) => {
    const palette = palettesById.get(paletteId);
    if (palette === undefined) {
      throw new Error(`The server listed no palette called ${paletteId}.`);
    }
    return paletteGradient(palette.colors);
  };
  for (const field of settingFields(effect.params_schema, new Set(palettesById.keys()))) {
    switch (field.kind) {
      case "color":
        return stringAt(params, field.key);
      case "palette":
        return paletteGradientOf(stringAt(params, field.key));
      case "paint": {
        const paint = paintAt(params, field.key);
        return paint.kind === "color" ? paint.color : paletteGradientOf(paint.palette);
      }
      case "number":
      case "choice":
      case "boolean":
      case "unsupported":
        break;
    }
  }
  return undefined;
}

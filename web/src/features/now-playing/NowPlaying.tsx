import type { Effect, Params, StripState } from "../../api/client";
import {
  useEffects,
  usePresets,
  useSetBrightness,
  useSetPower,
  useShowScene,
  useStripState,
} from "../../api/queries";
import { effectOf, presetShowing } from "../../components/scenes";
import { withDefaults } from "../../components/settings/fields";
import { SettingsForm } from "../../components/settings/SettingsForm";
import { Slider } from "../../components/Slider";
import { ErrorNotice, Loading, MutationError } from "../../components/States";
import { useLiveEdit } from "./useLiveEdit";

/** What the strip is showing, with its power, brightness and settings to change live. */
export function NowPlaying() {
  const state = useStripState();
  const effects = useEffects();
  const presets = usePresets();

  if (state.isPending || effects.isPending || presets.isPending) {
    return <Loading label="Reading the strip" />;
  }
  if (state.isError) {
    return (
      <ErrorNotice title="Couldn't read the strip" error={state.error} onRetry={() => void state.refetch()} />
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
  if (presets.isError) {
    return (
      <ErrorNotice
        title="Couldn't load the presets"
        error={presets.error}
        onRetry={() => void presets.refetch()}
      />
    );
  }

  const effect = effectOf(effects.data, state.data.scene);
  const preset = presetShowing(presets.data, state.data.scene);
  return (
    <div className="grid gap-4 lg:grid-cols-[minmax(0,5fr)_minmax(0,7fr)] lg:items-start">
      <section className="rounded-3xl border border-line bg-panel p-5">
        <div className="flex items-start justify-between gap-4">
          <div className="min-w-0">
            <p className="text-xs font-medium tracking-widest text-ink-faint uppercase">
              {state.data.power ? "Now showing" : "Off, ready to show"}
            </p>
            <h1 className="mt-1 truncate text-3xl font-semibold tracking-tight">
              {preset === undefined ? effect.name : preset.name}
            </h1>
            <p className="mt-1 text-sm text-ink-muted">
              {preset === undefined ? effect.description : `${effect.name} · ${preset.description}`}
            </p>
          </div>
          <PowerButton power={state.data.power} />
        </div>
        <Brightness state={state.data} />
        <p className="mt-2 text-xs text-ink-faint">
          Drawing about {formatAmps(state.data.estimated_milliamps)} of the supply's{" "}
          {formatAmps(state.data.max_milliamps)}.
        </p>
      </section>

      <section className="rounded-3xl border border-line bg-panel p-5">
        <h2 className="mb-5 text-sm font-medium tracking-widest text-ink-faint uppercase">
          {effect.name} settings
        </h2>
        <LiveSettings key={effect.id} effect={effect} params={state.data.scene.params} />
      </section>
    </div>
  );
}

function PowerButton({ power }: { power: boolean }) {
  const setPower = useSetPower();
  return (
    <div className="flex flex-col items-end gap-1">
      <button
        type="button"
        aria-pressed={power}
        aria-label={power ? "Turn the strip off" : "Turn the strip on"}
        disabled={setPower.isPending}
        onClick={() => {
          setPower.mutate(!power);
        }}
        className="grid size-14 shrink-0 place-items-center rounded-full border border-line-strong bg-panel-raised text-ink-muted transition-all aria-pressed:border-glow aria-pressed:bg-glow aria-pressed:text-on-glow aria-pressed:shadow-[0_0_32px] aria-pressed:shadow-glow-soft disabled:opacity-60"
      >
        <svg
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth={2.2}
          strokeLinecap="round"
          aria-hidden
          className="size-6"
        >
          <path d="M12 3v8" />
          <path d="M6.3 6.8a8 8 0 1 0 11.4 0" />
        </svg>
      </button>
      <MutationError error={setPower.error} />
    </div>
  );
}

function Brightness({ state }: { state: StripState }) {
  const setBrightness = useSetBrightness();
  const [brightness, changeBrightness] = useLiveEdit(state.brightness, setBrightness.mutate);
  return (
    <div className="mt-6">
      <div className="flex items-baseline justify-between">
        <span className="text-sm font-medium">Brightness</span>
        <span className="text-sm text-glow tabular-nums">{Math.round(brightness * 100)}%</span>
      </div>
      <Slider
        label="Brightness"
        value={brightness}
        minimum={0}
        maximum={1}
        step={0.01}
        onChange={changeBrightness}
      />
      <MutationError error={setBrightness.error} />
    </div>
  );
}

/** The showing effect's settings; each change is sent to the strip once the user pauses. */
function LiveSettings({ effect, params }: { effect: Effect; params: Params | undefined }) {
  const showScene = useShowScene();
  const [values, changeValues] = useLiveEdit(
    withDefaults(effect.params_schema, params),
    (changed: Params, options: { onSettled: () => void }) => {
      showScene.mutate({ effect: effect.id, params: changed }, options);
    },
  );
  return (
    <div className="space-y-4">
      <SettingsForm effect={effect} values={values} onChange={changeValues} />
      <MutationError error={showScene.error} />
    </div>
  );
}

function formatAmps(milliamps: number): string {
  return `${(milliamps / 1000).toFixed(1)} A`;
}

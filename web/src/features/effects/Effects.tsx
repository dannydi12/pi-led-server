import { useState } from "react";
import type { Effect, Params } from "../../api/client";
import { useEffects, useShowScene, useStripState } from "../../api/queries";
import { groupBy } from "../../components/groupBy";
import { labelFor, withDefaults } from "../../components/settings/fields";
import { SettingsForm } from "../../components/settings/SettingsForm";
import { EmptyNotice, ErrorNotice, Loading, MutationError } from "../../components/States";

/** Every effect, with its settings to adjust before showing it. */
export function Effects() {
  const effects = useEffects();
  const [selectedId, setSelectedId] = useState<string | null>(null);

  if (effects.isPending) {
    return <Loading label="Loading effects" />;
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
  if (effects.data.length === 0) {
    return <EmptyNotice title="No effects">The server doesn't list any effects.</EmptyNotice>;
  }

  const selected = effects.data.find((effect) => effect.id === selectedId);
  const groups = groupBy(effects.data, (effect) => effect.category);
  return (
    <div className="grid gap-6 lg:grid-cols-[minmax(0,2fr)_minmax(0,3fr)] lg:items-start">
      <div className={`space-y-8 ${selected === undefined ? "" : "hidden lg:block"}`}>
        {[...groups].map(([category, categoryEffects]) => (
          <section key={category}>
            <h2 className="mb-3 text-xs font-medium tracking-widest text-ink-faint uppercase">
              {labelFor(category)}
            </h2>
            <ul className="space-y-2">
              {categoryEffects.map((effect) => (
                <li key={effect.id}>
                  <button
                    type="button"
                    aria-current={effect.id === selectedId}
                    onClick={() => {
                      setSelectedId(effect.id);
                      // On a phone the editor replaces the list, so start it from the top.
                      window.scrollTo({ top: 0 });
                    }}
                    className="w-full rounded-2xl border border-line bg-panel px-4 py-3 text-left transition-colors hover:border-line-strong aria-[current=true]:border-glow"
                  >
                    <span className="block font-medium text-ink">{effect.name}</span>
                    <span className="mt-0.5 block text-sm text-ink-muted">{effect.description}</span>
                  </button>
                </li>
              ))}
            </ul>
          </section>
        ))}
      </div>

      {selected === undefined ? (
        <p className="hidden rounded-3xl border border-dashed border-line-strong p-8 text-center text-sm text-ink-muted lg:block">
          Pick an effect to adjust its settings before showing it.
        </p>
      ) : (
        <EffectEditor
          key={selected.id}
          effect={selected}
          onClose={() => {
            setSelectedId(null);
          }}
        />
      )}
    </div>
  );
}

/** An effect's settings as a draft, sent to the strip only when the user chooses to show it. */
function EffectEditor({ effect, onClose }: { effect: Effect; onClose: () => void }) {
  const state = useStripState();
  const showScene = useShowScene();
  const showing = state.data?.scene.effect === effect.id;
  const [draft, setDraft] = useState<Params>(() =>
    withDefaults(effect.params_schema, showing ? state.data?.scene.params : undefined),
  );

  return (
    <section className="rounded-3xl border border-line bg-panel p-5 lg:sticky lg:top-44">
      <button
        type="button"
        onClick={onClose}
        className="mb-4 text-sm text-ink-muted transition-colors hover:text-ink lg:hidden"
      >
        ← All effects
      </button>
      <p className="text-xs font-medium tracking-widest text-ink-faint uppercase">
        {labelFor(effect.category)}
      </p>
      <h1 className="mt-1 text-2xl font-semibold tracking-tight">{effect.name}</h1>
      <p className="mt-1 text-sm text-ink-muted">{effect.description}</p>

      <div className="mt-6">
        <SettingsForm
          effect={effect}
          values={draft}
          onChange={(values) => {
            setDraft(values);
            showScene.reset();
          }}
        />
      </div>

      <div className="mt-8 flex flex-wrap items-center gap-3">
        <button
          type="button"
          disabled={showScene.isPending}
          onClick={() => {
            showScene.mutate({ effect: effect.id, params: draft });
          }}
          className="rounded-xl bg-glow px-5 py-3 font-semibold text-on-glow shadow-[0_0_32px] shadow-glow-soft transition-opacity disabled:opacity-50"
        >
          {showScene.isPending ? "Showing…" : "Show on the strip"}
        </button>
        <button
          type="button"
          onClick={() => {
            setDraft(withDefaults(effect.params_schema, undefined));
            showScene.reset();
          }}
          className="rounded-xl border border-line-strong px-4 py-3 text-sm text-ink-muted transition-colors hover:text-ink"
        >
          Reset settings
        </button>
        {showScene.isSuccess && <span className="text-sm text-live">Showing now</span>}
      </div>
      <div className="mt-3">
        <MutationError error={showScene.error} />
      </div>
    </section>
  );
}

import { useId, useState, type ReactNode } from "react";
import type { Effect, Preset, Scene, Schedule, ScheduleAction, Weekday } from "../../api/client";
import { useSaveSchedule, useStripState } from "../../api/queries";
import { effectOf, presetShowing } from "../../components/scenes";
import { MutationError } from "../../components/States";
import { Switch } from "../../components/Switch";
import { WEEKDAYS } from "./weekdays";

/**
 * What the schedule does. `scene` keeps the scene an existing schedule already shows, for one
 * that matches no preset (it was saved from what was showing at the time).
 */
type ActionChoice =
  | { kind: "preset"; presetId: string }
  | { kind: "showing" }
  | { kind: "scene"; scene: Scene }
  | { kind: "off" };

interface Draft {
  name: string;
  at: string;
  days: Weekday[];
  enabled: boolean;
  action: ActionChoice;
}

/** Creates a schedule, or edits `schedule` when one is given. */
export function ScheduleForm({
  schedule,
  presets,
  effects,
  onDone,
}: {
  schedule: Schedule | null;
  presets: readonly Preset[];
  effects: readonly Effect[];
  onDone: () => void;
}) {
  const state = useStripState();
  const save = useSaveSchedule();
  const [draft, setDraft] = useState<Draft>(() => initialDraft(schedule, presets));
  const nameId = useId();
  const timeId = useId();

  function update(change: Partial<Draft>) {
    setDraft((current) => ({ ...current, ...change }));
  }

  function toggleDay(day: Weekday) {
    const days = draft.days.includes(day)
      ? draft.days.filter((chosen) => chosen !== day)
      : [...draft.days, day];
    update({ days });
  }

  const [firstPreset] = presets;
  const keptScene = sceneWithoutPreset(schedule, presets);
  const action = scheduleAction(draft.action, presets, state.data?.scene);
  const canSave = draft.name.trim() !== "" && draft.days.length > 0 && action !== undefined;

  return (
    <form
      className="mx-auto max-w-2xl space-y-6 rounded-3xl border border-line bg-panel p-5"
      onSubmit={(event) => {
        event.preventDefault();
        if (action === undefined) {
          return;
        }
        save.mutate(
          {
            id: schedule === null ? null : schedule.id,
            schedule: {
              name: draft.name.trim(),
              enabled: draft.enabled,
              at: draft.at,
              days: draft.days,
              action,
            },
          },
          { onSuccess: onDone },
        );
      }}
    >
      <div className="flex items-center justify-between gap-4">
        <h1 className="text-2xl font-semibold tracking-tight">
          {schedule === null ? "New schedule" : "Edit schedule"}
        </h1>
        <button type="button" onClick={onDone} className="text-sm text-ink-muted hover:text-ink">
          Cancel
        </button>
      </div>

      <div className="grid gap-4 sm:grid-cols-[1fr_auto]">
        <Field label="Name" htmlFor={nameId}>
          <input
            id={nameId}
            required
            maxLength={60}
            placeholder="Morning sunrise"
            value={draft.name}
            onChange={(event) => {
              update({ name: event.currentTarget.value });
            }}
            className={inputClass}
          />
        </Field>
        <Field label="Time" htmlFor={timeId}>
          <input
            id={timeId}
            type="time"
            required
            value={draft.at}
            onChange={(event) => {
              update({ at: event.currentTarget.value });
            }}
            className={`${inputClass} tabular-nums`}
          />
        </Field>
      </div>

      <fieldset>
        <legend className="text-sm font-medium">Days</legend>
        <div className="mt-2 grid grid-cols-7 gap-1.5">
          {WEEKDAYS.map(({ day, shortName, name }) => (
            <button
              key={day}
              type="button"
              aria-pressed={draft.days.includes(day)}
              aria-label={name}
              onClick={() => {
                toggleDay(day);
              }}
              className="rounded-xl border border-line bg-panel-raised py-2.5 text-sm text-ink-muted transition-colors aria-pressed:border-glow aria-pressed:bg-glow aria-pressed:font-semibold aria-pressed:text-on-glow"
            >
              {shortName}
            </button>
          ))}
        </div>
        {draft.days.length === 0 && <p className="mt-2 text-xs text-danger">Choose at least one day.</p>}
      </fieldset>

      <fieldset className="space-y-2">
        <legend className="text-sm font-medium">What happens</legend>
        {firstPreset !== undefined && (
          <ActionOption
            checked={draft.action.kind === "preset"}
            label="Show a preset"
            onSelect={() => {
              update({ action: { kind: "preset", presetId: firstPreset.id } });
            }}
          >
            {draft.action.kind === "preset" && (
              <select
                aria-label="Preset"
                value={draft.action.presetId}
                onChange={(event) => {
                  update({ action: { kind: "preset", presetId: event.currentTarget.value } });
                }}
                className={`${inputClass} mt-2`}
              >
                {presets.map((preset) => (
                  <option key={preset.id} value={preset.id}>
                    {preset.name}
                  </option>
                ))}
              </select>
            )}
          </ActionOption>
        )}
        {keptScene !== undefined && (
          <ActionOption
            checked={draft.action.kind === "scene"}
            label={`Show the ${effectOf(effects, keptScene).name} scene it was saved with`}
            onSelect={() => {
              update({ action: { kind: "scene", scene: keptScene } });
            }}
          />
        )}
        <ActionOption
          checked={draft.action.kind === "showing"}
          label={showingLabel(state.data?.scene, presets, effects)}
          onSelect={() => {
            update({ action: { kind: "showing" } });
          }}
        />
        <ActionOption
          checked={draft.action.kind === "off"}
          label="Turn the strip off"
          onSelect={() => {
            update({ action: { kind: "off" } });
          }}
        />
      </fieldset>

      <div className="flex items-center justify-between gap-4">
        <span className="text-sm font-medium">Enabled</span>
        <Switch
          label="Enabled"
          checked={draft.enabled}
          onChange={(enabled) => {
            update({ enabled });
          }}
        />
      </div>

      <MutationError error={save.error} />
      <button
        type="submit"
        disabled={!canSave || save.isPending}
        className="w-full rounded-xl bg-glow px-4 py-3 font-semibold text-on-glow shadow-[0_0_32px] shadow-glow-soft transition-opacity disabled:opacity-40"
      >
        {save.isPending ? "Saving…" : "Save schedule"}
      </button>
    </form>
  );
}

const inputClass =
  "w-full rounded-xl border border-line-strong bg-panel-raised px-3 py-3 text-ink placeholder:text-ink-faint focus:border-glow focus:outline-none";

function Field({ label, htmlFor, children }: { label: string; htmlFor: string; children: ReactNode }) {
  return (
    <div>
      <label htmlFor={htmlFor} className="text-sm font-medium">
        {label}
      </label>
      <div className="mt-2">{children}</div>
    </div>
  );
}

function ActionOption({
  checked,
  label,
  onSelect,
  children,
}: {
  checked: boolean;
  label: string;
  onSelect: () => void;
  children?: ReactNode;
}) {
  return (
    <div
      className={`rounded-xl border p-3 transition-colors ${checked ? "border-glow bg-glow-soft" : "border-line bg-panel-raised"}`}
    >
      <label className="flex cursor-pointer items-center gap-3 text-sm">
        <input
          type="radio"
          name="action"
          checked={checked}
          onChange={onSelect}
          className="size-4 accent-glow"
        />
        {label}
      </label>
      {children}
    </div>
  );
}

/** The scene an existing schedule shows when it matches no preset, so editing can keep it. */
function sceneWithoutPreset(schedule: Schedule | null, presets: readonly Preset[]): Scene | undefined {
  if (schedule === null || schedule.action.kind === "off") {
    return undefined;
  }
  const { scene } = schedule.action;
  return presetShowing(presets, scene) === undefined ? scene : undefined;
}

function initialDraft(schedule: Schedule | null, presets: readonly Preset[]): Draft {
  if (schedule === null) {
    const [firstPreset] = presets;
    return {
      name: "",
      at: "07:00",
      days: WEEKDAYS.map(({ day }) => day),
      enabled: true,
      action: firstPreset === undefined ? { kind: "showing" } : { kind: "preset", presetId: firstPreset.id },
    };
  }
  return {
    name: schedule.name,
    at: schedule.at.slice(0, 5),
    days: schedule.days,
    enabled: schedule.enabled,
    action: actionChoice(schedule.action, presets),
  };
}

function actionChoice(action: ScheduleAction, presets: readonly Preset[]): ActionChoice {
  if (action.kind === "off") {
    return { kind: "off" };
  }
  const preset = presetShowing(presets, action.scene);
  if (preset === undefined) {
    return { kind: "scene", scene: action.scene };
  }
  return { kind: "preset", presetId: preset.id };
}

/** The action to save, or nothing while the scene it needs is still loading. */
function scheduleAction(
  choice: ActionChoice,
  presets: readonly Preset[],
  showing: Scene | undefined,
): ScheduleAction | undefined {
  switch (choice.kind) {
    case "preset": {
      const preset = presets.find((candidate) => candidate.id === choice.presetId);
      return preset === undefined ? undefined : { kind: "scene", scene: preset.scene };
    }
    case "showing":
      return showing === undefined ? undefined : { kind: "scene", scene: showing };
    case "scene":
      return { kind: "scene", scene: choice.scene };
    case "off":
      return { kind: "off" };
  }
}

function showingLabel(
  showing: Scene | undefined,
  presets: readonly Preset[],
  effects: readonly Effect[],
): string {
  if (showing === undefined) {
    return "Show what's showing now";
  }
  const preset = presetShowing(presets, showing);
  const name = preset === undefined ? effectOf(effects, showing).name : preset.name;
  return `Show what's showing now (${name})`;
}

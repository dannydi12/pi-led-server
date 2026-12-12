import { useState } from "react";
import type { Effect, Preset, Schedule, ScheduleInput } from "../../api/client";
import { useDeleteSchedule, useEffects, usePresets, useSaveSchedule, useSchedules } from "../../api/queries";
import { effectOf, presetShowing } from "../../components/scenes";
import { EmptyNotice, ErrorNotice, Loading, MutationError } from "../../components/States";
import { Switch } from "../../components/Switch";
import { ScheduleForm } from "./ScheduleForm";
import { describeDays } from "./weekdays";

/** Which schedule the form is open for: a new one, or an existing one being edited. */
type Editing = { kind: "new" } | { kind: "existing"; schedule: Schedule };

/** Scenes that start by themselves at a time of day, and times the strip turns off. */
export function Schedules() {
  const schedules = useSchedules();
  const presets = usePresets();
  const effects = useEffects();
  const [editing, setEditing] = useState<Editing | null>(null);

  if (schedules.isPending || presets.isPending || effects.isPending) {
    return <Loading label="Loading schedules" />;
  }
  if (schedules.isError) {
    return (
      <ErrorNotice
        title="Couldn't load the schedules"
        error={schedules.error}
        onRetry={() => void schedules.refetch()}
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
  if (effects.isError) {
    return (
      <ErrorNotice
        title="Couldn't load the effects"
        error={effects.error}
        onRetry={() => void effects.refetch()}
      />
    );
  }

  if (editing !== null) {
    return (
      <ScheduleForm
        schedule={editing.kind === "existing" ? editing.schedule : null}
        presets={presets.data}
        effects={effects.data}
        onDone={() => {
          setEditing(null);
        }}
      />
    );
  }

  const sorted = schedules.data.toSorted((first, second) => first.at.localeCompare(second.at));
  return (
    <div className="mx-auto max-w-2xl">
      <div className="mb-5 flex items-center justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold tracking-tight">Schedules</h1>
          <p className="mt-1 text-sm text-ink-muted">Times are in the Pi's time zone.</p>
        </div>
        <button
          type="button"
          onClick={() => {
            setEditing({ kind: "new" });
          }}
          className="rounded-xl bg-glow px-4 py-2.5 text-sm font-semibold text-on-glow shadow-[0_0_24px] shadow-glow-soft"
        >
          New schedule
        </button>
      </div>
      {sorted.length === 0 ? (
        <EmptyNotice title="No schedules yet">
          Wake up to a sunrise on weekdays, or turn the strip off at bedtime.
        </EmptyNotice>
      ) : (
        <ul className="space-y-3">
          {sorted.map((schedule) => (
            <ScheduleCard
              key={schedule.id}
              schedule={schedule}
              presets={presets.data}
              effects={effects.data}
              onEdit={() => {
                setEditing({ kind: "existing", schedule });
                window.scrollTo({ top: 0 });
              }}
            />
          ))}
        </ul>
      )}
    </div>
  );
}

function ScheduleCard({
  schedule,
  presets,
  effects,
  onEdit,
}: {
  schedule: Schedule;
  presets: readonly Preset[];
  effects: readonly Effect[];
  onEdit: () => void;
}) {
  const save = useSaveSchedule();
  const remove = useDeleteSchedule();
  const { id, ...input } = schedule;

  function setEnabled(enabled: boolean) {
    const changed: ScheduleInput = { ...input, enabled };
    save.mutate({ id, schedule: changed });
  }

  return (
    <li
      className={`rounded-2xl border border-line bg-panel p-4 transition-opacity ${schedule.enabled ? "" : "opacity-60"}`}
    >
      <div className="flex items-start justify-between gap-4">
        <div className="min-w-0">
          <p className="text-3xl font-semibold tracking-tight tabular-nums">{schedule.at.slice(0, 5)}</p>
          <p className="mt-1 truncate font-medium">{schedule.name}</p>
          <p className="mt-0.5 text-sm text-ink-muted">
            {describeDays(schedule.days)} · {describeAction(schedule, presets, effects)}
          </p>
        </div>
        <Switch
          label={`${schedule.name} enabled`}
          checked={schedule.enabled}
          disabled={save.isPending}
          onChange={setEnabled}
        />
      </div>
      <div className="mt-3 flex gap-2">
        <button
          type="button"
          onClick={onEdit}
          className="rounded-lg border border-line-strong px-3 py-1.5 text-sm text-ink-muted transition-colors hover:text-ink"
        >
          Edit
        </button>
        <button
          type="button"
          disabled={remove.isPending}
          onClick={() => {
            if (window.confirm(`Delete the schedule "${schedule.name}"?`)) {
              remove.mutate(id);
            }
          }}
          className="rounded-lg px-3 py-1.5 text-sm text-danger transition-colors hover:bg-danger-soft"
        >
          Delete
        </button>
      </div>
      <MutationError error={save.error ?? remove.error} />
    </li>
  );
}

function describeAction(schedule: Schedule, presets: readonly Preset[], effects: readonly Effect[]): string {
  const { action } = schedule;
  if (action.kind === "off") {
    return "Turns the strip off";
  }
  const preset = presetShowing(presets, action.scene);
  return `Shows ${preset === undefined ? effectOf(effects, action.scene).name : preset.name}`;
}

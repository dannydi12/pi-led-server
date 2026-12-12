"""The one place that changes what the strip shows: it tells the engine and saves the change."""

import asyncio
import logging
from datetime import date, datetime
from uuid import UUID

from pi_led.effects.base import Scene
from pi_led.engine import Engine
from pi_led.schedules import Schedule, ScheduleInput, ShowScene, TurnOff
from pi_led.state import SavedState, StateStore

logger = logging.getLogger(__name__)

SCHEDULE_CHECK_SECONDS = 20


class ScheduleNotFoundError(LookupError):
    pass


class Lights:
    """Changed only from the event loop, by the API routes and the schedule check, so changes run one
    at a time: each reads the saved state, changes it and rewrites the whole file."""

    def __init__(self, engine: Engine, store: StateStore, state: SavedState) -> None:
        self._engine = engine
        self._store = store
        self._state = state
        self._last_runs: dict[UUID, date] = {}

    @property
    def state(self) -> SavedState:
        return self._state

    def show(self, scene: Scene) -> None:
        """Show `scene` and turn the strip on."""
        self._engine.show(scene)
        self._engine.set_power(True)
        state = self._state
        self._save(
            SavedState(power=True, brightness=state.brightness, scene=scene, schedules=state.schedules)
        )

    def set_power(self, power: bool) -> None:
        self._engine.set_power(power)
        state = self._state
        self._save(
            SavedState(power=power, brightness=state.brightness, scene=state.scene, schedules=state.schedules)
        )

    def set_brightness(self, brightness: float) -> None:
        self._engine.set_brightness(brightness)
        state = self._state
        self._save(
            SavedState(power=state.power, brightness=brightness, scene=state.scene, schedules=state.schedules)
        )

    def add_schedule(self, schedule: ScheduleInput) -> Schedule:
        created = Schedule.create(schedule)
        self._save_schedules((*self._state.schedules, created))
        return created

    def replace_schedule(self, schedule_id: UUID, schedule: ScheduleInput) -> Schedule:
        self._require_schedule(schedule_id)
        replaced = Schedule.create(schedule, schedule_id)
        schedules = tuple(
            replaced if existing.id == schedule_id else existing for existing in self._state.schedules
        )
        self._save_schedules(schedules)
        return replaced

    def delete_schedule(self, schedule_id: UUID) -> None:
        self._require_schedule(schedule_id)
        self._save_schedules(
            tuple(existing for existing in self._state.schedules if existing.id != schedule_id)
        )

    def run_due_schedules(self, now: datetime) -> None:
        for schedule in self._state.schedules:
            if not schedule.is_due(now, self._last_runs.get(schedule.id)):
                continue
            self._last_runs[schedule.id] = now.date()
            logger.info("Running schedule %r", schedule.name)
            match schedule.action:
                case ShowScene(scene=scene):
                    self.show(scene)
                case TurnOff():
                    self.set_power(False)

    async def run_schedules_forever(self) -> None:
        while True:
            # Schedules are written in the Pi's local time, so they're compared with a naive local time.
            self.run_due_schedules(datetime.now())
            await asyncio.sleep(SCHEDULE_CHECK_SECONDS)

    def _require_schedule(self, schedule_id: UUID) -> None:
        if not any(existing.id == schedule_id for existing in self._state.schedules):
            raise ScheduleNotFoundError(schedule_id)

    def _save_schedules(self, schedules: tuple[Schedule, ...]) -> None:
        state = self._state
        self._save(
            SavedState(power=state.power, brightness=state.brightness, scene=state.scene, schedules=schedules)
        )

    def _save(self, state: SavedState) -> None:
        self._state = state
        self._store.save(state)

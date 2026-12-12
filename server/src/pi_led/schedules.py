"""Scenes that start by themselves at a time of day, such as Sunrise at 7:00 on weekdays."""

from datetime import date, datetime, time, timedelta
from typing import Annotated, Literal
from uuid import UUID, uuid4

from pydantic import AfterValidator, BaseModel, ConfigDict, Field

from pi_led.effects.base import Scene

type Weekday = Literal["mon", "tue", "wed", "thu", "fri", "sat", "sun"]

WEEKDAYS: tuple[Weekday, ...] = ("mon", "tue", "wed", "thu", "fri", "sat", "sun")

GRACE = timedelta(minutes=5)
"""How long after its time a schedule may still run, so a late check or a quick restart doesn't skip it."""


class ShowScene(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["scene"] = "scene"
    scene: Scene


class TurnOff(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    kind: Literal["off"] = "off"


type ScheduleAction = Annotated[ShowScene | TurnOff, Field(discriminator="kind")]


def _to_local_minute(at: time) -> time:
    if at.tzinfo is not None:
        raise ValueError("Give the time without a time zone: schedules run in the Pi's local time")
    return at.replace(second=0, microsecond=0)


class ScheduleInput(BaseModel):
    """A schedule as the web remote creates or edits it."""

    model_config = ConfigDict(extra="forbid", frozen=True)

    name: Annotated[str, Field(min_length=1, max_length=60)]
    enabled: bool
    at: Annotated[
        time,
        AfterValidator(_to_local_minute),
        Field(description="Local time of day in the Pi's time zone. Seconds are dropped."),
    ]
    days: Annotated[frozenset[Weekday], Field(min_length=1)]
    action: ScheduleAction


class Schedule(ScheduleInput):
    id: UUID

    @classmethod
    def create(cls, schedule: ScheduleInput, schedule_id: UUID | None = None) -> "Schedule":
        """A schedule from the remote's input: a new one, or `schedule_id`'s replacement when editing."""
        return cls(
            id=schedule_id or uuid4(),
            name=schedule.name,
            enabled=schedule.enabled,
            at=schedule.at,
            days=schedule.days,
            action=schedule.action,
        )

    def is_due(self, now: datetime, last_run: date | None) -> bool:
        """Whether to run at `now` (local time): it's enabled, today is one of its days, its time
        passed less than `GRACE` ago, and it hasn't already run today."""
        starts = datetime.combine(now.date(), self.at)
        return (
            self.enabled
            and WEEKDAYS[now.weekday()] in self.days
            and starts <= now < starts + GRACE
            and last_run != now.date()
        )

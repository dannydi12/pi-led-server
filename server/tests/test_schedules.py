from datetime import date, datetime, time

import pytest
from pydantic import ValidationError

from pi_led.schedules import Schedule, ScheduleInput, TurnOff

MONDAY = date(2026, 12, 14)
SUNDAY = date(2026, 12, 13)
SATURDAY = date(2026, 12, 19)


def weekday_seven_am(*, enabled: bool = True) -> Schedule:
    return Schedule.create(
        ScheduleInput(
            name="Wake up",
            enabled=enabled,
            at=time(7, 0),
            days=frozenset({"mon", "tue", "wed", "thu", "fri"}),
            action=TurnOff(),
        )
    )


@pytest.mark.parametrize(
    ("now", "last_run", "enabled", "due"),
    [
        (datetime.combine(MONDAY, time(7, 0)), None, True, True),
        (datetime.combine(MONDAY, time(7, 4, 59)), None, True, True),
        (datetime.combine(MONDAY, time(7, 1)), SUNDAY, True, True),
        (datetime.combine(MONDAY, time(6, 59, 59)), None, True, False),
        (datetime.combine(MONDAY, time(7, 5)), None, True, False),
        (datetime.combine(MONDAY, time(23, 0)), None, True, False),
        (datetime.combine(MONDAY, time(7, 1)), MONDAY, True, False),
        (datetime.combine(SATURDAY, time(7, 1)), None, True, False),
        (datetime.combine(MONDAY, time(7, 1)), None, False, False),
    ],
    ids=[
        "at its time",
        "just inside the grace window",
        "ran yesterday, so runs again today",
        "a second before its time",
        "as the grace window ends",
        "a restart late in the day",
        "already ran today",
        "a day it isn't set for",
        "disabled",
    ],
)
def test_schedule_is_due(now: datetime, last_run: date | None, enabled: bool, due: bool) -> None:
    assert weekday_seven_am(enabled=enabled).is_due(now, last_run) is due


@pytest.mark.parametrize(
    ("at", "expected"),
    [("07:00", time(7, 0)), ("07:00:45.5", time(7, 0))],
    ids=["to the minute", "seconds dropped"],
)
def test_schedule_time_is_kept_to_the_minute(at: str, expected: time) -> None:
    schedule = ScheduleInput.model_validate(
        {"name": "Wake up", "enabled": True, "at": at, "days": ["mon"], "action": {"kind": "off"}}
    )

    assert schedule.at == expected


def test_schedule_time_with_a_time_zone_is_rejected() -> None:
    with pytest.raises(ValidationError, match="local time"):
        ScheduleInput.model_validate(
            {
                "name": "Wake up",
                "enabled": True,
                "at": "07:00+02:00",
                "days": ["mon"],
                "action": {"kind": "off"},
            }
        )

from datetime import time
from pathlib import Path

from pi_led.schedules import Schedule, ScheduleInput, ShowScene, TurnOff
from pi_led.state import FIRST_RUN, SavedState, StateStore


def test_first_run_shows_the_default(tmp_path: Path) -> None:
    assert StateStore(tmp_path).load() == FIRST_RUN


def test_saved_state_loads_back_unchanged_and_leaves_only_the_state_file(tmp_path: Path) -> None:
    saved = SavedState(
        power=False,
        brightness=0.3,
        scene=FIRST_RUN.scene,
        schedules=(
            Schedule.create(
                ScheduleInput(
                    name="Evening",
                    enabled=True,
                    at=time(19, 30),
                    days=frozenset({"sat", "sun"}),
                    action=ShowScene(scene=FIRST_RUN.scene),
                )
            ),
            Schedule.create(
                ScheduleInput(
                    name="Lights out",
                    enabled=False,
                    at=time(23, 0),
                    days=frozenset({"mon"}),
                    action=TurnOff(),
                )
            ),
        ),
    )
    store = StateStore(tmp_path)

    store.save(FIRST_RUN)
    store.save(saved)

    assert StateStore(tmp_path).load() == saved
    assert [path.name for path in tmp_path.iterdir()] == ["state.json"]

"""What the strip is showing and the schedules, saved to disk so a restart or power cut resumes them."""

import os
from pathlib import Path
from typing import Annotated

from pydantic import BaseModel, ConfigDict, Field

from pi_led.effects.base import Scene
from pi_led.effects.flow import Flow, FlowParams
from pi_led.schedules import Schedule

type Brightness = Annotated[float, Field(ge=0, le=1, description="0 is off, 1 is full brightness.")]


class SavedState(BaseModel):
    model_config = ConfigDict(extra="forbid", frozen=True)

    power: bool
    brightness: Brightness
    scene: Scene
    schedules: tuple[Schedule, ...]


FIRST_RUN = SavedState(
    power=True,
    brightness=0.5,
    scene=Scene.of(Flow, FlowParams(palette="aurora", speed=0.5)),
    schedules=(),
)
"""What a brand-new install shows before anyone chooses anything."""


class StateStore:
    def __init__(self, state_dir: Path) -> None:
        self._path = state_dir / "state.json"

    def load(self) -> SavedState:
        if not self._path.exists():
            return FIRST_RUN
        return SavedState.model_validate_json(self._path.read_bytes())

    def save(self, state: SavedState) -> None:
        """Write a temporary file and rename it over the old one, so a power cut can't leave half a file."""
        temporary = self._path.with_suffix(".tmp")
        with temporary.open("wb") as file:
            file.write(state.model_dump_json(indent=2).encode())
            file.flush()
            os.fsync(file.fileno())
        temporary.replace(self._path)

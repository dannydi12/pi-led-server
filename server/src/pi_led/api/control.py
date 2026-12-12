"""The routes the web remote and scripts use to see and change what the strip shows."""

from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, ConfigDict, Field, JsonValue

from pi_led.api.auth import Auth
from pi_led.color import HexColor
from pi_led.effects import EFFECTS
from pi_led.effects.base import Category
from pi_led.engine import Engine
from pi_led.lights import Lights, ScheduleNotFoundError
from pi_led.palettes import PALETTES, PaletteId
from pi_led.presets import PRESETS
from pi_led.scene import Scene
from pi_led.schedules import Schedule, ScheduleInput
from pi_led.state import Brightness


class Response(BaseModel):
    model_config = ConfigDict(frozen=True)


class EffectInfo(Response):
    id: str
    name: str
    description: str
    category: Category
    params_schema: dict[str, JsonValue] = Field(description="JSON Schema for the effect's `params`.")


class PaletteInfo(Response):
    id: PaletteId
    name: str
    colors: list[HexColor]


class PresetInfo(Response):
    id: str
    name: str
    description: str
    scene: Scene


class StripState(Response):
    power: bool
    brightness: Brightness
    scene: Scene = Field(description="The scene showing, with every setting written out.")
    led_count: int
    max_milliamps: int
    estimated_milliamps: float = Field(
        description="The strip's draw right now, estimated from the last frame."
    )


class PowerChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    power: bool


class BrightnessChange(BaseModel):
    model_config = ConfigDict(extra="forbid")

    brightness: Brightness


class ControlApi:
    """The routes that change the lights are async, so they run one at a time on the event loop as
    `Lights` needs, rather than on FastAPI's thread pool."""

    def __init__(self, lights: Lights, engine: Engine, led_count: int, max_milliamps: int) -> None:
        self._lights = lights
        self._engine = engine
        self._led_count = led_count
        self._max_milliamps = max_milliamps

    def list_effects(self) -> list[EffectInfo]:
        return [
            EffectInfo(
                id=effect.id,
                name=effect.name,
                description=effect.description,
                category=effect.category,
                params_schema=effect.Params.model_json_schema(),
            )
            for effect in EFFECTS.values()
        ]

    def list_palettes(self) -> list[PaletteInfo]:
        return [
            PaletteInfo(id=palette_id, name=palette.name, colors=list(palette.stops))
            for palette_id, palette in PALETTES.items()
        ]

    def list_presets(self) -> list[PresetInfo]:
        return [
            PresetInfo(
                id=preset.id,
                name=preset.name,
                description=preset.description,
                scene=preset.scene.with_defaults(),
            )
            for preset in PRESETS
        ]

    def get_state(self) -> StripState:
        state = self._lights.state
        return StripState(
            power=state.power,
            brightness=state.brightness,
            scene=state.scene.with_defaults(),
            led_count=self._led_count,
            max_milliamps=self._max_milliamps,
            estimated_milliamps=self._engine.estimated_milliamps(),
        )

    async def show_scene(self, scene: Scene) -> StripState:
        """Crossfade to `scene` and turn the strip on."""
        self._lights.show(scene)
        return self.get_state()

    async def set_power(self, change: PowerChange) -> StripState:
        self._lights.set_power(change.power)
        return self.get_state()

    async def set_brightness(self, change: BrightnessChange) -> StripState:
        self._lights.set_brightness(change.brightness)
        return self.get_state()

    def list_schedules(self) -> list[Schedule]:
        return list(self._lights.state.schedules)

    async def add_schedule(self, schedule: ScheduleInput) -> Schedule:
        return self._lights.add_schedule(schedule)

    async def replace_schedule(self, schedule_id: UUID, schedule: ScheduleInput) -> Schedule:
        try:
            return self._lights.replace_schedule(schedule_id, schedule)
        except ScheduleNotFoundError as error:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No schedule with that id") from error

    async def delete_schedule(self, schedule_id: UUID) -> None:
        try:
            self._lights.delete_schedule(schedule_id)
        except ScheduleNotFoundError as error:
            raise HTTPException(status.HTTP_404_NOT_FOUND, "No schedule with that id") from error

    def router(self, auth: Auth) -> APIRouter:
        router = APIRouter(prefix="/api", dependencies=[Depends(auth.require)])
        router.add_api_route("/effects", self.list_effects, methods=["GET"], tags=["catalog"])
        router.add_api_route("/palettes", self.list_palettes, methods=["GET"], tags=["catalog"])
        router.add_api_route("/presets", self.list_presets, methods=["GET"], tags=["catalog"])
        router.add_api_route("/state", self.get_state, methods=["GET"], tags=["strip"])
        router.add_api_route("/scene", self.show_scene, methods=["PUT"], tags=["strip"])
        router.add_api_route("/power", self.set_power, methods=["PUT"], tags=["strip"])
        router.add_api_route("/brightness", self.set_brightness, methods=["PUT"], tags=["strip"])
        router.add_api_route("/schedules", self.list_schedules, methods=["GET"], tags=["schedules"])
        router.add_api_route(
            "/schedules",
            self.add_schedule,
            methods=["POST"],
            status_code=status.HTTP_201_CREATED,
            tags=["schedules"],
        )
        router.add_api_route(
            "/schedules/{schedule_id}", self.replace_schedule, methods=["PUT"], tags=["schedules"]
        )
        router.add_api_route(
            "/schedules/{schedule_id}",
            self.delete_schedule,
            methods=["DELETE"],
            status_code=status.HTTP_204_NO_CONTENT,
            tags=["schedules"],
        )
        return router

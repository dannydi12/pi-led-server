import asyncio
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import APIRouter, FastAPI, HTTPException, status
from fastapi.responses import FileResponse

from pi_led.api.auth import Auth
from pi_led.api.control import ControlApi
from pi_led.api.live import LiveApi
from pi_led.audio import AudioFeed
from pi_led.engine import Engine
from pi_led.lights import Lights
from pi_led.settings import Settings
from pi_led.state import StateStore
from pi_led.strips import open_strip


def create_app(settings: Settings) -> FastAPI:
    store = StateStore(settings.state_dir)
    state = store.load()
    audio = AudioFeed()
    engine = Engine(
        open_strip(settings),
        led_count=settings.led_count,
        max_milliamps=settings.max_milliamps,
        audio=audio,
        scene=state.scene,
        power=state.power,
        brightness=state.brightness,
    )
    lights = Lights(engine, store, state)

    @asynccontextmanager
    async def lifespan(_: FastAPI) -> AsyncGenerator[None]:
        engine.start()
        schedules = asyncio.create_task(lights.run_schedules_forever())
        try:
            yield
        finally:
            schedules.cancel()
            engine.stop()

    app = FastAPI(title="Pi LED", lifespan=lifespan)
    auth = Auth(settings.api_token)
    app.include_router(auth.router())
    app.include_router(ControlApi(lights, engine, settings.led_count, settings.max_milliamps).router(auth))
    app.include_router(LiveApi(engine, audio).router(auth))
    app.include_router(health_router())
    if settings.web_dir is not None:
        app.include_router(web_router(settings.web_dir))
    return app


def health_router() -> APIRouter:
    router = APIRouter()

    def health() -> dict[str, str]:
        """Unauthenticated, so deploy scripts can tell when the server is up."""
        return {"status": "ok"}

    router.add_api_route("/api/health", health, methods=["GET"], tags=["health"])
    return router


def web_router(web_dir: Path) -> APIRouter:
    """Serves the built web remote, with `index.html` for any path that isn't a file (the remote's routes).

    The files are listed once at startup and each request is looked up in that list, so a request's
    path never reaches the file system and can't name a file outside `web_dir`.
    """
    files = {file.relative_to(web_dir).as_posix(): file for file in web_dir.rglob("*") if file.is_file()}
    index = web_dir / "index.html"
    router = APIRouter(include_in_schema=False)

    def serve(path: str) -> FileResponse:
        if path.startswith("api/"):
            raise HTTPException(status.HTTP_404_NOT_FOUND)
        return FileResponse(files.get(path, index))

    router.add_api_route("/{path:path}", serve, methods=["GET"])
    return router

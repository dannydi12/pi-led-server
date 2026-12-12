"""Live connections with the web remote: the strip's frames out, a microphone's sound levels in."""

import asyncio

import numpy as np
from fastapi import APIRouter, Depends, WebSocket, WebSocketDisconnect, status

from pi_led.api.auth import Auth
from pi_led.audio import BAND_COUNT, AudioFeed
from pi_led.engine import Engine

PREVIEW_FRAMES_PER_SECOND = 25


class LiveApi:
    def __init__(self, engine: Engine, audio: AudioFeed) -> None:
        self._engine = engine
        self._audio = audio

    async def preview(self, websocket: WebSocket) -> None:
        """Sends the strip's pixels as binary messages: one red, green, blue byte triple per LED."""
        await websocket.accept()
        try:
            while True:
                await websocket.send_bytes(self._engine.pixels().tobytes())
                await asyncio.sleep(1 / PREVIEW_FRAMES_PER_SECOND)
        except WebSocketDisconnect:
            return

    async def listen(self, websocket: WebSocket) -> None:
        """Receives sound levels as binary messages of `BAND_COUNT` bytes: bass first, 0 silent, 255 loud."""
        await websocket.accept()
        try:
            while True:
                message = await websocket.receive_bytes()
                if len(message) != BAND_COUNT:
                    await websocket.close(
                        status.WS_1003_UNSUPPORTED_DATA, f"Send {BAND_COUNT} bytes per reading"
                    )
                    return
                self._audio.update(np.frombuffer(message, dtype=np.uint8) / 255)
        except WebSocketDisconnect:
            return

    def router(self, auth: Auth) -> APIRouter:
        router = APIRouter(prefix="/api/live", dependencies=[Depends(auth.require_websocket)])
        router.add_api_websocket_route("/preview", self.preview)
        router.add_api_websocket_route("/audio", self.listen)
        return router

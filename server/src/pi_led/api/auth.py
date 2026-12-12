"""Who may control the strip: anyone holding the API token.

Scripts and shortcuts send it as `Authorization: Bearer <token>`. The web remote trades it once
for a session cookie that JavaScript can't read, so the token never sits in the browser's storage.
The cookie holds an HMAC of the token rather than the token itself, so changing the token signs
every browser out.
"""

import hashlib
import hmac

from fastapi import (
    APIRouter,
    Depends,
    HTTPException,
    Request,
    Response,
    WebSocket,
    WebSocketException,
    status,
)
from pydantic import BaseModel, ConfigDict, SecretStr

SESSION_COOKIE = "pi_led_session"
SESSION_MAX_AGE_SECONDS = 365 * 24 * 60 * 60


class SignIn(BaseModel):
    model_config = ConfigDict(extra="forbid")

    token: str


class Auth:
    def __init__(self, api_token: SecretStr) -> None:
        self._token = api_token.get_secret_value().encode()
        self._session = hmac.new(self._token, b"web-session", hashlib.sha256).hexdigest().encode()

    def require(self, request: Request) -> None:
        """Dependency for HTTP routes."""
        if not self._is_authorized(request.headers.get("authorization"), request.cookies.get(SESSION_COOKIE)):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Sign in with the API token")

    def require_websocket(self, websocket: WebSocket) -> None:
        """Dependency for WebSocket routes, which the browser opens with the session cookie."""
        if not self._is_authorized(
            websocket.headers.get("authorization"), websocket.cookies.get(SESSION_COOKIE)
        ):
            raise WebSocketException(status.WS_1008_POLICY_VIOLATION, "Sign in with the API token")

    def _is_authorized(self, authorization: str | None, session: str | None) -> bool:
        if authorization is not None:
            scheme, _, presented = authorization.partition(" ")
            return scheme.lower() == "bearer" and hmac.compare_digest(presented.encode(), self._token)
        if session is not None:
            return hmac.compare_digest(session.encode(), self._session)
        return False

    def sign_in(self, body: SignIn, response: Response) -> None:
        """Exchange the API token for a session cookie."""
        if not hmac.compare_digest(body.token.encode(), self._token):
            raise HTTPException(status.HTTP_401_UNAUTHORIZED, "That token isn't right")
        response.set_cookie(
            SESSION_COOKIE,
            self._session.decode(),
            max_age=SESSION_MAX_AGE_SECONDS,
            httponly=True,
            samesite="strict",
        )

    def sign_out(self, response: Response) -> None:
        response.delete_cookie(SESSION_COOKIE, httponly=True, samesite="strict")

    def check_session(self) -> None:
        """Succeeds when the caller is signed in, so the remote knows whether to ask for the token."""

    def router(self) -> APIRouter:
        router = APIRouter(prefix="/api/session", tags=["session"])
        no_content = status.HTTP_204_NO_CONTENT
        router.add_api_route("", self.sign_in, methods=["POST"], status_code=no_content)
        signed_in = [Depends(self.require)]
        router.add_api_route(
            "", self.sign_out, methods=["DELETE"], status_code=no_content, dependencies=signed_in
        )
        router.add_api_route(
            "", self.check_session, methods=["GET"], status_code=no_content, dependencies=signed_in
        )
        return router

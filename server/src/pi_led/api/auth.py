"""Who may control the strip: anyone holding the API token.

Scripts and shortcuts send it as `Authorization: Bearer <token>`. The web remote trades it once
for a session cookie that JavaScript can't read, so the token never sits in the browser's storage.
The cookie holds an HMAC of the token rather than the token itself, so changing the token signs
every browser out.

The cookie is SameSite=Lax rather than Strict so that opening the remote from a link or a home
screen icon still counts as signed in. Every request that changes the strip is a PUT, POST or
DELETE, which Lax never sends the cookie with from another site. The remote's check on every
load sends the cookie again with a fresh year, so a browser that's used never runs out.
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
        self._set_session_cookie(response)

    def check_session(self, request: Request, response: Response) -> None:
        """Succeeds when the caller is signed in, so the remote knows whether to ask for the token.

        A browser gets its cookie back with a fresh year. A script that sent the token gets none.
        """
        if SESSION_COOKIE in request.cookies:
            self._set_session_cookie(response)

    def _set_session_cookie(self, response: Response) -> None:
        response.set_cookie(
            SESSION_COOKIE,
            self._session.decode(),
            max_age=SESSION_MAX_AGE_SECONDS,
            httponly=True,
            samesite="lax",
        )

    def router(self) -> APIRouter:
        router = APIRouter(prefix="/api/session", tags=["session"])
        no_content = status.HTTP_204_NO_CONTENT
        router.add_api_route("", self.sign_in, methods=["POST"], status_code=no_content)
        router.add_api_route(
            "",
            self.check_session,
            methods=["GET"],
            status_code=no_content,
            dependencies=[Depends(self.require)],
        )
        return router

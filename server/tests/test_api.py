import re
from collections.abc import Iterator
from pathlib import Path
from uuid import uuid4

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient
from pydantic import TypeAdapter
from starlette.websockets import WebSocketDisconnect

from pi_led.app import create_app
from pi_led.audio import BAND_COUNT
from pi_led.settings import Settings, load_settings

OPEN_ROUTES = {("GET", "/api/health"), ("POST", "/api/session")}
"""The only routes anyone may call without the API token."""

WEBSOCKET_ROUTES = ["/api/live/preview", "/api/live/audio"]


@pytest.fixture
def settings(environment: dict[str, str]) -> Settings:
    return load_settings(environment)


@pytest.fixture
def app(settings: Settings) -> FastAPI:
    return create_app(settings)


@pytest.fixture
def client(app: FastAPI) -> Iterator[TestClient]:
    with TestClient(app) as client:
        yield client


@pytest.fixture
def signed_in(settings: Settings) -> dict[str, str]:
    return {"Authorization": f"Bearer {settings.api_token.get_secret_value()}"}


def every_api_route(app: FastAPI) -> list[tuple[str, str]]:
    """Each method and path the OpenAPI document lists, with any id in the path filled in."""
    paths = TypeAdapter(dict[str, dict[str, object]]).validate_python(app.openapi()["paths"])
    return [
        (method.upper(), re.sub(r"\{\w+\}", str(uuid4()), path))
        for path, operations in paths.items()
        for method in operations
    ]


def test_every_route_except_health_and_sign_in_needs_the_token(
    app: FastAPI, client: TestClient, signed_in: dict[str, str]
) -> None:
    routes = every_api_route(app)
    assert set(routes) >= OPEN_ROUTES

    for method, path in routes:
        if (method, path) in OPEN_ROUTES:
            continue
        assert client.request(method, path).status_code == 401, (method, path)
        wrong_token = {"Authorization": "Bearer not-the-token-but-just-as-long-as-it"}
        assert client.request(method, path, headers=wrong_token).status_code == 401, (method, path)
        assert client.request(method, path, headers=signed_in).status_code != 401, (method, path)


def test_session_cookie_signs_the_browser_in(client: TestClient, settings: Settings) -> None:
    signed_in = client.post("/api/session", json={"token": settings.api_token.get_secret_value()})

    assert signed_in.status_code == 204
    cookie_attributes = {part.strip().lower() for part in signed_in.headers["set-cookie"].split(";")}
    assert {"httponly", "samesite=lax"} <= cookie_attributes
    assert client.get("/api/state").status_code == 200
    assert client.get("/api/session").status_code == 204


def test_checking_the_session_renews_the_cookie(client: TestClient, settings: Settings) -> None:
    signed_in = client.post("/api/session", json={"token": settings.api_token.get_secret_value()})

    checked = client.get("/api/session")

    assert checked.headers["set-cookie"] == signed_in.headers["set-cookie"]


def test_wrong_token_gets_no_session(client: TestClient) -> None:
    response = client.post("/api/session", json={"token": "not-the-token-but-just-as-long-as-it"})

    assert response.status_code == 401
    assert "set-cookie" not in response.headers
    assert client.get("/api/state").status_code == 401


@pytest.mark.parametrize(
    "scene",
    [
        {"effect": "no-such-effect"},
        {"effect": "flow", "params": {"speed": 99}},
        {"effect": "flow", "params": {"no_such_setting": 1}},
    ],
    ids=["unknown effect", "setting out of range", "unknown setting"],
)
def test_invalid_scene_is_rejected_and_nothing_changes(
    client: TestClient, signed_in: dict[str, str], scene: dict[str, object]
) -> None:
    before = client.get("/api/state", headers=signed_in).json()

    assert client.put("/api/scene", json=scene, headers=signed_in).status_code == 422
    assert client.get("/api/state", headers=signed_in).json()["scene"] == before["scene"]


def test_valid_scene_is_shown_and_turns_the_strip_on(client: TestClient, signed_in: dict[str, str]) -> None:
    client.put("/api/power", json={"power": False}, headers=signed_in)

    response = client.put("/api/scene", json={"effect": "flow", "params": {"speed": 2.5}}, headers=signed_in)

    assert response.status_code == 200
    state = client.get("/api/state", headers=signed_in).json()
    assert state["power"] is True
    assert state["scene"]["effect"] == "flow"
    assert state["scene"]["params"]["speed"] == 2.5


def test_schedules_are_created_replaced_and_deleted(client: TestClient, signed_in: dict[str, str]) -> None:
    schedule = {
        "name": "Lights out",
        "enabled": True,
        "at": "23:00",
        "days": ["mon", "tue"],
        "action": {"kind": "off"},
    }

    created = client.post("/api/schedules", json=schedule, headers=signed_in)
    assert created.status_code == 201
    schedule_id = created.json()["id"]
    assert client.get("/api/schedules", headers=signed_in).json() == [created.json()]

    replaced = client.put(
        f"/api/schedules/{schedule_id}", json={**schedule, "name": "Bedtime"}, headers=signed_in
    )
    assert replaced.status_code == 200
    assert replaced.json()["id"] == schedule_id
    assert [saved["name"] for saved in client.get("/api/schedules", headers=signed_in).json()] == ["Bedtime"]

    assert client.delete(f"/api/schedules/{schedule_id}", headers=signed_in).status_code == 204
    assert client.get("/api/schedules", headers=signed_in).json() == []


@pytest.mark.parametrize("method", ["PUT", "DELETE"])
def test_unknown_schedule_is_not_found(client: TestClient, signed_in: dict[str, str], method: str) -> None:
    schedule = {
        "name": "Lights out",
        "enabled": True,
        "at": "23:00",
        "days": ["mon"],
        "action": {"kind": "off"},
    }

    response = client.request(method, f"/api/schedules/{uuid4()}", json=schedule, headers=signed_in)

    assert response.status_code == 404


@pytest.mark.parametrize("path", WEBSOCKET_ROUTES)
def test_websocket_refuses_a_connection_without_the_token(client: TestClient, path: str) -> None:
    with pytest.raises(WebSocketDisconnect) as refused, client.websocket_connect(path):
        pass

    assert refused.value.code == 1008


def test_preview_sends_three_bytes_per_led(
    client: TestClient, settings: Settings, signed_in: dict[str, str]
) -> None:
    with client.websocket_connect("/api/live/preview", headers=signed_in) as preview:
        assert len(preview.receive_bytes()) == settings.led_count * 3


def test_audio_rejects_a_reading_of_the_wrong_length(client: TestClient, signed_in: dict[str, str]) -> None:
    with client.websocket_connect("/api/live/audio", headers=signed_in) as audio:
        audio.send_bytes(bytes(BAND_COUNT))
        audio.send_bytes(bytes(BAND_COUNT - 1))

        with pytest.raises(WebSocketDisconnect) as closed:
            audio.receive_bytes()

    assert closed.value.code == 1003


@pytest.mark.parametrize(
    "path",
    ["/..%2Fsecret.txt", "/%2e%2e/secret.txt", "/assets/..%2F..%2Fsecret.txt", "//{outside}", "/a%00b"],
    ids=["encoded slash", "encoded dots", "from a subfolder", "absolute path", "null byte"],
)
def test_web_remote_never_serves_a_file_outside_its_folder(
    environment: dict[str, str], tmp_path: Path, path: str
) -> None:
    web_dir = tmp_path / "web"
    (web_dir / "assets").mkdir(parents=True)
    (web_dir / "index.html").write_text("the remote")
    (web_dir / "assets" / "app.js").write_text("the script")
    outside = tmp_path / "secret.txt"
    outside.write_text("the secret")
    app = create_app(load_settings({**environment, "PI_LED_WEB_DIR": str(web_dir)}))
    client = TestClient(app)

    assert client.get("/assets/app.js").text == "the script"
    assert client.get("/schedules").text == "the remote"
    assert client.get(path.format(outside=outside.as_posix().lstrip("/"))).text == "the remote"

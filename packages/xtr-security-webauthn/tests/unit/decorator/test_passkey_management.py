"""The marker that injects what a passkey page is rendered from."""

from __future__ import annotations

import pytest
from fastapi import APIRouter, FastAPI
from fastapi import Response as FrameworkResponse
from starlette.requests import Request

from tests.support.locators import OneServiceLocator
from tests.support.passkey_routes import PasskeyRoutes
from xtr_security_webauthn.controller._passkey_page import PasskeyPage
from xtr_security_webauthn.decorator import PasskeyManagement
from xtr_security_webauthn.routing import webauthn_enrollment_routes

pytestmark = pytest.mark.anyio


async def test_the_page_finds_every_route_where_it_is_mounted_and_is_never_cached() -> None:
    router = APIRouter()
    webauthn_enrollment_routes(router)
    app = FastAPI()
    app.include_router(router, prefix="/me")
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    connection = Request({"type": "http", "method": "GET", "path": "/", "app": app, "state": {}})
    response = FrameworkResponse()
    page = PasskeyPage(routes.guard(), OneServiceLocator(routes.inventory()).as_locator())

    context = await PasskeyManagement()._resolve(connection, response, routes.request(), page)

    assert context.paths == {
        "webauthn_passkey_list": "/me/account/passkeys/list",
        "webauthn_registration_options": "/me/account/passkeys/options",
        "webauthn_registration_result": "/me/account/passkeys/register",
        "webauthn_passkey_rename": "/me/account/passkeys/rename",
        "webauthn_passkey_remove": "/me/account/passkeys/remove",
    }
    assert response.headers["cache-control"] == "no-store"


async def test_a_route_no_routes_file_includes_is_linked_to_nowhere() -> None:
    routes = PasskeyRoutes()
    _ = routes.sign_in()
    connection = Request(
        {"type": "http", "method": "GET", "path": "/", "app": FastAPI(), "state": {}}
    )
    page = PasskeyPage(routes.guard(), OneServiceLocator(routes.inventory()).as_locator())

    context = await PasskeyManagement()._resolve(
        connection, FrameworkResponse(), routes.request(), page
    )

    assert set(context.paths.values()) == {None}

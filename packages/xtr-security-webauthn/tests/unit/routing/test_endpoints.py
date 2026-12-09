"""The endpoints of the passkey routes, and the resource registering them."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from fastapi import APIRouter, FastAPI
from fastapi.routing import APIRoute
from starlette.requests import Request
from xtr_http_kernel.routing import paths_by_endpoint
from xtr_http_kernel.routing.decorator import route_resources_of

from tests.support.passkey_routes import PasskeyRoutes
from xtr_security_webauthn.routing import (
    passkey_list,
    passkey_remove,
    passkey_rename,
    registration_options,
    registration_result,
    webauthn_enrollment_routes,
)

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from xtr_http_kernel.bridge import Response

pytestmark = pytest.mark.anyio


def _routes() -> list[APIRoute]:
    router = APIRouter()
    webauthn_enrollment_routes(router)
    return [route for route in router.routes if isinstance(route, APIRoute)]


def test_the_resource_is_the_passkeys() -> None:
    assert route_resources_of(webauthn_enrollment_routes) == ("webauthn_enrollment",)


def test_the_routes_answer_at_their_default_paths_under_their_names() -> None:
    mounted = {route.name: (route.path, tuple(sorted(route.methods or ()))) for route in _routes()}

    assert mounted == {
        "webauthn_passkey_list": ("/account/passkeys/list", ("GET",)),
        "webauthn_registration_options": ("/account/passkeys/options", ("POST",)),
        "webauthn_registration_result": ("/account/passkeys/register", ("POST",)),
        "webauthn_passkey_rename": ("/account/passkeys/rename", ("POST",)),
        "webauthn_passkey_remove": ("/account/passkeys/remove", ("POST",)),
    }


def test_every_operation_is_described_under_an_identifier_of_its_own() -> None:
    identifiers = [route.unique_id for route in _routes()]

    assert len(identifiers) == len(set(identifiers))


def test_a_route_is_found_by_its_endpoint_once_moved_and_renamed() -> None:
    router = APIRouter()
    webauthn_enrollment_routes(router)
    for route in router.routes:
        if isinstance(route, APIRoute):
            route.name = f"shop_{route.name}"
    app = FastAPI()
    app.include_router(router, prefix="/me")

    assert paths_by_endpoint(app.routes)[passkey_remove] == "/me/account/passkeys/remove"


def _endpoints() -> list[Callable[..., Awaitable[Response]]]:
    """Return every endpoint, bound to its controller on a firewall running no passkeys."""
    routes = PasskeyRoutes(firewall=None)
    registration, passkeys = routes.registration_controller(), routes.passkey_controller()

    def bound(
        endpoint: Callable[..., Awaitable[Response]], controller: object
    ) -> Callable[..., Awaitable[Response]]:
        async def call(request: object, response: object, connection: object) -> Response:
            return await endpoint(controller, request, response, connection)

        return call

    return [
        bound(passkey_list, passkeys),
        bound(registration_options, registration),
        bound(registration_result, registration),
        bound(passkey_rename, passkeys),
        bound(passkey_remove, passkeys),
    ]


@pytest.mark.parametrize("index", range(5))
async def test_each_endpoint_hands_its_controller_the_request(index: int) -> None:
    endpoint = _endpoints()[index]
    connection = Request({"type": "http", "method": "POST", "path": "/", "state": {}})

    answered = await endpoint(PasskeyRoutes().request(), PasskeyRoutes.response(), connection)

    assert answered.get_status_code() == 404

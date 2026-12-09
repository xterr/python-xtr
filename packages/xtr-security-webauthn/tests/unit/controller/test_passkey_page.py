"""Reading what a passkey page is rendered from, for the request rendering it."""

from __future__ import annotations

import pytest
from xtr_security_core.exception import AccessDeniedError

from tests.support.locators import OneServiceLocator
from tests.support.passkey_routes import PasskeyRoutes
from tests.support.records import CREDENTIAL_ID, a_credential_record, a_user_entity
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn.controller._passkey_page import PasskeyPage

pytestmark = pytest.mark.anyio

_PATHS = {"webauthn_passkey_list": "/account/passkeys/list"}


def _page(routes: PasskeyRoutes) -> PasskeyPage:
    return PasskeyPage(routes.guard(), OneServiceLocator(routes.inventory()).as_locator())


async def test_the_page_shows_the_user_s_passkeys_and_where_each_route_is() -> None:
    routes = PasskeyRoutes()
    assert await routes.entities.save_user_entity(a_user_entity())
    await routes.records.save_credential_record(a_credential_record())
    _ = routes.sign_in(credential_id=CREDENTIAL_ID)

    context = await _page(routes).context_of(routes.request(method="GET"), _PATHS)

    assert [(entry["id"], entry["current"]) for entry in context.passkeys] == [
        (base64url(CREDENTIAL_ID), True)
    ]
    assert context.signal is not None
    assert context.paths == _PATHS


async def test_a_firewall_running_no_passkeys_shows_none() -> None:
    routes = PasskeyRoutes(firewall=None)

    context = await _page(routes).context_of(routes.request(method="GET"), _PATHS)

    assert (context.passkeys, context.signal, context.paths) == ((), None, _PATHS)


async def test_a_sign_in_not_finished_is_denied() -> None:
    routes = PasskeyRoutes()

    with pytest.raises(AccessDeniedError):
        _ = await _page(routes).context_of(routes.request(method="GET"), _PATHS)

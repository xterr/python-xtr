"""Remembering a passkey sign-in, served: off unless allowed, and retired with a changed factor.

A passkey sign-in asks the firewall's remember-me for no cookie unless its
configuration allows it, whatever the request asks. Allowed, the cookie it
gets is a remembered sign-in, which may not manage passkeys, and which the
security stamp it was signed over retires once a passkey is removed.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest

from tests.fixtures.remembered_passkeys.config import REMEMBERED_ENV
from tests.support.served_passkeys import (
    CHECK,
    Stores,
    beside,
    challenge_of,
    json_of,
    options,
    serving,
)
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._endpoint_paths import LIST_PATH, REMOVE_PATH

if TYPE_CHECKING:
    import httpx

    from tests.support.virtual_authenticator import VirtualCredential

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.remembered_passkeys"
_COOKIE: Final = "REMEMBERME"


async def _asking_to_be_remembered(
    client: httpx.AsyncClient, stores: Stores, credential: VirtualCredential
) -> httpx.Response:
    challenge = challenge_of(await options(client))
    assertion = stores.authenticator.get(credential, challenge)
    return await client.post(f"{CHECK}?_remember_me=1", json=assertion)


async def _carrying_only_the_cookie(
    client: httpx.AsyncClient, cookie: str, path: str
) -> httpx.Response:
    async with beside(client) as other:
        return await other.get(path, headers={"cookie": f"{_COOKIE}={cookie}"})


async def test_a_passkey_sign_in_asked_to_be_remembered_is_not_by_default() -> None:
    stores = Stores()
    async with serving(stores, fixture=_FIXTURE) as client:
        answer = await _asking_to_be_remembered(client, stores, await stores.holding())

    assert answer.status_code == 200, answer.text
    assert _COOKIE not in answer.cookies


async def test_a_remembered_passkey_sign_in_may_not_manage_passkeys() -> None:
    stores = Stores()
    async with serving(stores, fixture=_FIXTURE, env=REMEMBERED_ENV) as client:
        answer = await _asking_to_be_remembered(client, stores, await stores.holding())
        cookie = answer.cookies[_COOKIE]

        me = await _carrying_only_the_cookie(client, cookie, "/me")
        listed = await _carrying_only_the_cookie(client, cookie, LIST_PATH)

    assert json_of(me) == {"token": "RememberMeToken"}
    assert listed.status_code == 401


async def test_removing_a_passkey_retires_the_cookie_signed_over_the_old_stamp() -> None:
    stores = Stores()
    async with serving(stores, fixture=_FIXTURE, env=REMEMBERED_ENV) as client:
        kept = await stores.holding()
        removed = await stores.holding()
        answer = await _asking_to_be_remembered(client, stores, kept)
        cookie = answer.cookies[_COOKIE]
        before = await _carrying_only_the_cookie(client, cookie, "/me")

        removal = await client.post(
            REMOVE_PATH, json={"credential_id": base64url(removed.credential_id)}
        )
        after = await _carrying_only_the_cookie(client, cookie, "/me")

    assert json_of(before) == {"token": "RememberMeToken"}
    assert removal.json() == {"status": "removed", "last_passkey": False}
    assert json_of(after) == {"token": None}

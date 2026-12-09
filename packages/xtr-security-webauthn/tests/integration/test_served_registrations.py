"""Registering a passkey, served: what is stored of it, and what is refused or dropped.

The id stored is the one the authenticator attested, and whether the passkey is
discoverable is what the browser reported; two first registrations of one user
at once store one user; and a registration a session left pending is dropped
once the session signs in again or out.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, Final, cast

import pytest
from xtr_http_foundation import MemorySessionStorage, SessionStorageInterface

from tests.fixtures.passkey_app.config import KEPT_SESSION_ENV
from tests.support.served_passkeys import (
    HANDLE,
    Stores,
    challenge_of,
    json_of,
    registered,
    serving,
    signed_in,
)
from xtr_security_webauthn._base64url import decoded_base64url
from xtr_security_webauthn._endpoint_paths import (
    REGISTRATION_OPTIONS_PATH,
    REGISTRATION_RESULT_PATH,
)
from xtr_security_webauthn.options_storage._session_items import PENDING_KEY

if TYPE_CHECKING:
    import httpx

pytestmark = pytest.mark.anyio

_SESSION_COOKIE: Final = "xtr_session"


async def _made(client: httpx.AsyncClient, stores: Stores) -> dict[str, object]:
    """Ask for a registration's options; return the browser's answer to them, unposted."""
    asked = json_of(await client.post(REGISTRATION_OPTIONS_PATH, json={}))
    user = cast("dict[str, str]", asked["user"])
    document, _ = stores.authenticator.create(
        challenge_of(asked), cast("bytes", decoded_base64url(user["id"]))
    )
    return document


async def test_a_raw_id_other_than_the_attested_one_is_refused() -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await signed_in(client, stores, await stores.holding())

        answer, made = await registered(client, stores, raw_id=b"\x0b" * 32)

        stored = [
            await stores.records.find_one_by_credential_id(credential_id)
            for credential_id in (made.credential_id, b"\x0b" * 32)
        ]

    assert (answer.status_code, answer.json()["error"]) == (422, "invalid_credential")
    assert stored == [None, None]


@pytest.mark.parametrize("resident_key", [True, False, None])
async def test_whether_a_passkey_is_discoverable_is_what_the_browser_reported(
    resident_key: bool | None,
) -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await signed_in(client, stores, await stores.holding())

        answer, made = await registered(client, stores, resident_key=resident_key)
        record = await stores.records.find_one_by_credential_id(made.credential_id)

    assert answer.status_code == 201, answer.text
    assert record is not None
    assert record.is_discoverable() is resident_key


async def test_two_first_registrations_of_one_user_at_once_store_one_user() -> None:
    stores = Stores()
    async with serving(stores) as client:
        _ = await signed_in(client, stores, await stores.holding())
        # The user holds no entity now, as one signed in other than by passkey
        # does: each registration's options are made for an entity of its own.
        entity = await stores.entities.find_one_by_user_handle(HANDLE)
        assert entity is not None
        await stores.entities.remove_user_entity(entity)
        documents = [await _made(client, stores) for _ in range(2)]

        answers = await asyncio.gather(
            *(
                client.post(REGISTRATION_RESULT_PATH, json={"credential": document})
                for document in documents
            )
        )
        kept = await stores.entities.find_one_by_user_identifier("default", "ada")

    assert sorted((answer.status_code, json_of(answer).get("error")) for answer in answers) == [
        (201, None),
        (409, "registration_conflict"),
    ]
    assert kept is not None


async def test_signing_in_again_drops_the_registration_the_session_left_pending() -> None:
    stores = Stores()
    sessions = MemorySessionStorage()
    async with serving(stores, overrides={SessionStorageInterface: sessions}) as client:
        credential = await stores.holding()
        _ = await signed_in(client, stores, credential)
        document = await _made(client, stores)

        _ = await signed_in(client, stores, credential)
        session = await sessions.read(client.cookies[_SESSION_COOKIE])
        answer = await client.post(REGISTRATION_RESULT_PATH, json={"credential": document})

    assert session is not None
    assert session[PENDING_KEY] == []
    assert (answer.status_code, answer.json()["error"]) == (422, "invalid_credential")


async def test_signing_out_drops_the_registration_the_session_left_pending() -> None:
    stores = Stores()
    sessions = MemorySessionStorage()
    async with serving(
        stores, env=KEPT_SESSION_ENV, overrides={SessionStorageInterface: sessions}
    ) as client:
        _ = await signed_in(client, stores, await stores.holding())
        _ = await _made(client, stores)
        pending = await sessions.read(client.cookies[_SESSION_COOKIE])

        signed_out = await client.post("/logout")
        session = await sessions.read(client.cookies[_SESSION_COOKIE])

    assert pending is not None
    assert len(cast("list[object]", pending[PENDING_KEY])) == 1
    assert signed_out.status_code == 302
    assert session is not None
    assert session[PENDING_KEY] == []

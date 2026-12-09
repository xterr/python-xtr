"""The served application the integration tests drive, its stores and its browsers."""

from __future__ import annotations

import pytest

from tests.support.served_passkeys import (
    HANDLE,
    OPTIONS,
    Stores,
    allowed,
    beside,
    challenge_of,
    options,
    serving,
    signed_in,
)
from tests.support.virtual_authenticator import Flags
from xtr_security_webauthn.attestation_type import AttestationType

pytestmark = pytest.mark.anyio


async def test_passkeys_held_are_one_user_s_each_record_as_registered() -> None:
    stores = Stores()
    synced = Flags(backup_eligible=True, backup_state=True)

    first = await stores.holding(flags=synced, sign_count=5)
    second = await stores.holding(attestation_type=AttestationType.ATTESTATION_CA)
    third = await stores.holding(attestation_type=AttestationType.BASIC, attestation_trusted=True)

    entity = await stores.entities.find_one_by_user_handle(HANDLE)
    assert entity is not None
    held = await stores.records.find_all_for_user_entity(entity)
    assert [record.get_credential_id() for record in held] == [
        first.credential_id,
        second.credential_id,
        third.credential_id,
    ]
    assert (held[0].is_backup_eligible(), held[0].is_backed_up(), held[0].get_sign_count()) == (
        True,
        True,
        5,
    )
    assert held[1].get_attestation_type() is AttestationType.ATTESTATION_CA
    assert not held[1].is_attestation_trusted()
    assert held[2].is_attestation_trusted()


async def test_an_unreachable_store_fails_every_lookup() -> None:
    stores = Stores()
    stores.unreachable = True

    with pytest.raises(ConnectionError):
        _ = await stores.find_one_by_credential_id(b"\x01" * 16)


async def test_the_application_served_signs_in_a_passkey_the_stores_hold() -> None:
    stores = Stores()
    async with serving(stores) as client:
        answer = await signed_in(client, stores, await stores.holding())

    assert answer.status_code == 200, answer.text


async def test_options_carry_a_challenge_and_what_they_allow() -> None:
    stores = Stores()
    async with serving(stores) as client:
        credential = await stores.holding()

        named = await options(client, {"username": "ada"})

    assert len(challenge_of(named)) == 32
    assert allowed(named) == [credential.credential_id]


async def test_a_browser_beside_another_keeps_cookies_of_its_own() -> None:
    async with serving(Stores()) as client, beside(client, address="2001:db8::1") as other:
        _ = await client.post(OPTIONS, json={})

        assert client.cookies
        assert not other.cookies


async def test_stores_not_handed_over_leave_the_application_its_own() -> None:
    stores = Stores()
    async with serving(stores, handed_over=False) as client:
        answer = await signed_in(client, stores, await stores.holding())

    assert answer.status_code == 401

"""Changing a user's passkeys, served: who may, how often, at once, and who is told.

A change asks for a recent sign-in, which a passkey renews; the options of a
sign-in and of a registration count in one count per client; two removals at
once never leave a password-less user without a way in; and every
registration and removal — never a rename — is announced to the application.
"""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, final

import pytest
from xtr_clock import ClockInterface, MockClock

from tests.fixtures.passkey_app.config import THROTTLED_ENV
from tests.fixtures.passkey_app.listeners import FactorChanges
from tests.support.records import a_user_entity
from tests.support.served_passkeys import (
    HANDLE,
    OPTIONS,
    Stores,
    beside,
    json_of,
    registered,
    serving,
    signed_in,
)
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn._endpoint_paths import (
    REGISTRATION_OPTIONS_PATH,
    REMOVE_PATH,
    RENAME_PATH,
)
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Hashable, Sequence
    from datetime import datetime

    import httpx

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface

pytestmark = pytest.mark.anyio


@final
class _DeletesHeldOpen:
    """The passkeys' store, once armed holding every delete until two requests were let in.

    Each request first looks up the passkey its session signed in with; a
    delete waits for the second such lookup, so both removals are past it —
    both still signed in — before either deletes, and only the lock around
    the count and the delete keeps them apart.
    """

    def __init__(self, records: in_memory.CredentialRecordRepository) -> None:
        self._records = records
        self._looked_up = 0
        self._armed = False
        self._both_let_in = asyncio.Event()

    def arm(self) -> None:
        self._armed = True

    async def find_one_by_credential_id(
        self, credential_id: bytes
    ) -> CredentialRecordInterface | None:
        if self._armed:
            self._looked_up += 1
            if self._looked_up == 2:
                self._both_let_in.set()
        return await self._records.find_one_by_credential_id(credential_id)

    async def find_all_for_user_entity(
        self, user_entity: UserEntityInterface
    ) -> Sequence[CredentialRecordInterface]:
        return await self._records.find_all_for_user_entity(user_entity)

    async def record_usage(
        self,
        record: CredentialRecordInterface,
        *,
        expected_usage_count: int,
        challenge_digest: str,
        sign_count: int,
        backup_state: bool,
        uv_initialized: bool,
        used_at: datetime,
    ) -> bool:
        return await self._records.record_usage(
            record,
            expected_usage_count=expected_usage_count,
            challenge_digest=challenge_digest,
            sign_count=sign_count,
            backup_state=backup_state,
            uv_initialized=uv_initialized,
            used_at=used_at,
        )

    async def remove_credential_record(self, record: CredentialRecordInterface) -> bool:
        if self._armed:
            _ = await self._both_let_in.wait()
        return await self._records.remove_credential_record(record)


def _waits(answer: httpx.Response) -> bool:
    document = json_of(answer)
    return (
        answer.status_code == 429
        and document["error"] == "too_many_requests"
        and answer.headers["retry-after"] == str(document["retry_after"])
    )


async def test_a_sign_in_no_longer_recent_signs_in_again_with_a_passkey_to_change_one() -> None:
    stores = Stores()
    clock = MockClock()
    async with serving(stores, overrides={ClockInterface: clock}) as client:
        credential = await stores.holding()
        _ = await signed_in(client, stores, credential)
        clock.sleep(3 * 3600)

        stale = await client.post(REGISTRATION_OPTIONS_PATH, json={})
        again = await signed_in(client, stores, credential)
        renewed = await client.post(REGISTRATION_OPTIONS_PATH, json={})

    assert (stale.status_code, stale.json()["error"]) == (403, "reauthentication_required")
    assert again.status_code == 200, again.text
    assert renewed.status_code == 200, renewed.text


async def test_a_client_asking_for_options_past_its_limit_is_told_to_wait() -> None:
    async with serving(Stores(), env=THROTTLED_ENV) as client:
        answers = [await client.post(OPTIONS, json={}) for _ in range(3)]

    assert [answer.status_code for answer in answers[:2]] == [200, 200]
    assert _waits(answers[2])


async def test_ipv6_clients_in_one_slash_64_share_one_count() -> None:
    async with (
        serving(Stores(), env=THROTTLED_ENV, address="2001:db8:0:1::1") as client,
        beside(client, address="2001:db8:0:1::ffff") as neighbour,
        beside(client, address="2001:db8:0:2::1") as stranger,
    ):
        counted = [await client.post(OPTIONS, json={}) for _ in range(2)]
        shared = await neighbour.post(OPTIONS, json={})
        apart = await stranger.post(OPTIONS, json={})

    assert [answer.status_code for answer in counted] == [200, 200]
    assert _waits(shared)
    assert apart.status_code == 200


async def test_a_registration_s_options_count_with_the_sign_in_s() -> None:
    stores = Stores()
    async with serving(stores, env=THROTTLED_ENV) as client:
        _ = await signed_in(client, stores, await stores.holding())

        within = await client.post(REGISTRATION_OPTIONS_PATH, json={})
        past = await client.post(REGISTRATION_OPTIONS_PATH, json={})

    assert within.status_code == 200
    assert _waits(past)


async def test_a_registration_and_a_removal_are_announced_and_a_rename_is_not() -> None:
    stores = Stores()
    changes = FactorChanges()
    async with serving(stores, overrides={FactorChanges: changes}) as client:
        _ = await signed_in(client, stores, await stores.holding())
        answer, made = await registered(client, stores)
        encoded = base64url(made.credential_id)
        _ = await client.post(RENAME_PATH, json={"credential_id": encoded, "label": "Phone"})
        renamed = list(changes.changes)

        _ = await client.post(REMOVE_PATH, json={"credential_id": encoded})

    assert answer.status_code == 201, answer.text
    assert renamed == [("ada", "passkey", "enrolled")]
    assert changes.changes == [("ada", "passkey", "enrolled"), ("ada", "passkey", "removed")]


async def test_a_password_less_user_s_last_two_passkeys_removed_at_once_leave_one() -> None:
    stores = Stores()
    held_open = _DeletesHeldOpen(stores.records)
    overrides: dict[type | tuple[type, Hashable], object] = {
        CredentialRecordRepositoryInterface: held_open,
        in_memory.CredentialRecordRepository: held_open,
    }
    async with serving(stores, overrides=overrides) as client:
        held = [await stores.holding(), await stores.holding()]
        _ = await signed_in(client, stores, held[0])
        held_open.arm()

        answers = await asyncio.gather(
            *(
                client.post(REMOVE_PATH, json={"credential_id": base64url(each.credential_id)})
                for each in held
            )
        )
        left = await stores.records.find_all_for_user_entity(a_user_entity(user_handle=HANDLE))

    assert sorted((answer.status_code, json_of(answer).get("error")) for answer in answers) == [
        (200, None),
        (409, "last_sign_in_method"),
    ]
    assert len(left) == 1

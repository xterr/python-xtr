"""Forgetting every passkey a user holds, through the repositories that keep them."""

from __future__ import annotations

from typing import final

import pytest
from xtr_security_http.event.factor_changed_event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.records import OTHER_HANDLE, a_credential_record, a_user_entity
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.service.credentials_revoker import CredentialsRevoker

pytestmark = pytest.mark.anyio


@final
class _Bench:
    """The stores, the announcements, and the revoker over them."""

    def __init__(self) -> None:
        self.records = in_memory.CredentialRecordRepository()
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.announcements = Announcements(FactorChangedEvent)
        self.revoker = CredentialsRevoker(
            self.records, self.entities, self.announcements.dispatcher
        )

    async def holding(self) -> _Bench:
        assert await self.entities.save_user_entity(a_user_entity())
        assert await self.entities.save_user_entity(a_user_entity("bob", user_handle=OTHER_HANDLE))
        await self.records.save_credential_record(a_credential_record(b"\x0a" * 16))
        await self.records.save_credential_record(a_credential_record(b"\x0b" * 16))
        await self.records.save_credential_record(
            a_credential_record(b"\x0c" * 16, user_handle=OTHER_HANDLE)
        )
        return self


async def test_every_passkey_and_the_entity_of_the_user_are_forgotten() -> None:
    bench = await _Bench().holding()

    await bench.revoker.revoke_credentials_for_user("default", "ada")

    assert await bench.entities.find_one_by_user_identifier("default", "ada") is None
    assert await bench.records.find_one_by_credential_id(b"\x0a" * 16) is None
    assert await bench.records.find_one_by_credential_id(b"\x0b" * 16) is None


async def test_the_passkeys_forgotten_are_announced_once_as_removed() -> None:
    bench = await _Bench().holding()

    await bench.revoker.revoke_credentials_for_user("default", "ada")

    (event,) = bench.announcements.events
    assert isinstance(event, FactorChangedEvent)
    assert (
        event.get_user().get_user_identifier(),
        event.get_realm(),
        event.get_kind(),
        event.get_change(),
    ) == ("ada", "default", "passkey", "removed")


async def test_another_users_passkeys_stay() -> None:
    bench = await _Bench().holding()

    await bench.revoker.revoke_credentials_for_user("default", "ada")

    assert await bench.entities.find_one_by_user_identifier("default", "bob") is not None
    assert await bench.records.find_one_by_credential_id(b"\x0c" * 16) is not None


async def test_a_user_of_another_realm_is_left_alone_and_nothing_announced() -> None:
    bench = await _Bench().holding()

    await bench.revoker.revoke_credentials_for_user("admin", "ada")

    assert await bench.entities.find_one_by_user_identifier("default", "ada") is not None
    assert await bench.records.find_one_by_credential_id(b"\x0a" * 16) is not None
    assert bench.announcements.events == []


async def test_a_user_holding_nothing_is_no_error_and_nothing_announced() -> None:
    bench = await _Bench().holding()

    await bench.revoker.revoke_credentials_for_user("default", "nobody")

    assert await bench.entities.find_one_by_user_identifier("default", "ada") is not None
    assert bench.announcements.events == []


async def test_an_entity_holding_no_passkey_is_forgotten_and_nothing_announced() -> None:
    bench = _Bench()
    assert await bench.entities.save_user_entity(a_user_entity())

    await bench.revoker.revoke_credentials_for_user("default", "ada")

    assert await bench.entities.find_one_by_user_identifier("default", "ada") is None
    assert bench.announcements.events == []

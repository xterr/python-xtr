"""Forgetting every passkey a user holds, through the repositories that keep them."""

from __future__ import annotations

import pytest

from tests.support.records import OTHER_HANDLE, a_credential_record, a_user_entity
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.service.credentials_revoker import CredentialsRevoker

pytestmark = pytest.mark.anyio


async def _stores() -> tuple[
    in_memory.CredentialRecordRepository, in_memory.PublicKeyCredentialUserEntityRepository
]:
    records = in_memory.CredentialRecordRepository()
    entities = in_memory.PublicKeyCredentialUserEntityRepository()
    assert await entities.save_user_entity(a_user_entity())
    assert await entities.save_user_entity(a_user_entity("bob", user_handle=OTHER_HANDLE))
    await records.save_credential_record(a_credential_record(b"\x0a" * 16))
    await records.save_credential_record(a_credential_record(b"\x0b" * 16))
    await records.save_credential_record(
        a_credential_record(b"\x0c" * 16, user_handle=OTHER_HANDLE)
    )
    return records, entities


async def test_every_passkey_and_the_entity_of_the_user_are_forgotten() -> None:
    records, entities = await _stores()

    await CredentialsRevoker(records, entities).revoke_credentials_for_user("default", "ada")

    assert await entities.find_one_by_user_identifier("default", "ada") is None
    assert await records.find_one_by_credential_id(b"\x0a" * 16) is None
    assert await records.find_one_by_credential_id(b"\x0b" * 16) is None


async def test_another_users_passkeys_stay() -> None:
    records, entities = await _stores()

    await CredentialsRevoker(records, entities).revoke_credentials_for_user("default", "ada")

    assert await entities.find_one_by_user_identifier("default", "bob") is not None
    assert await records.find_one_by_credential_id(b"\x0c" * 16) is not None


async def test_a_user_of_another_realm_is_left_alone() -> None:
    records, entities = await _stores()

    await CredentialsRevoker(records, entities).revoke_credentials_for_user("admin", "ada")

    assert await entities.find_one_by_user_identifier("default", "ada") is not None
    assert await records.find_one_by_credential_id(b"\x0a" * 16) is not None


async def test_a_user_holding_nothing_is_no_error() -> None:
    records, entities = await _stores()

    await CredentialsRevoker(records, entities).revoke_credentials_for_user("default", "nobody")

    assert await entities.find_one_by_user_identifier("default", "ada") is not None

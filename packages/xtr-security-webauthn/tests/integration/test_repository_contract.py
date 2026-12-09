"""The same behaviour, asserted against every repository the package ships.

A deployment swaps one persistence for another by changing one line of
configuration, so the repositories have to answer identically — not only in
the shape of their methods, which a protocol already holds them to, but in what
they do: which caller wins a race for one sign-in, a replayed challenge, a
credential id or a user, and what a write of one value leaves of the others.

The stored repositories run against a real SQLite file, each read and write in
a unit of work of its own, as a deployment runs them. The races are run twice
over: once as two callers who both read before either wrote — the window a
compare-and-set closes — and once as callers let loose together.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from typing import TYPE_CHECKING

import pytest

from tests.support.orm import CONNECTION, stored
from tests.support.records import (
    AAGUID,
    CREDENTIAL_ID,
    EARLIER,
    HANDLE,
    LATER,
    NOW,
    OTHER_HANDLE,
    BareUserEntity,
    a_credential_record,
    a_user_entity,
)
from xtr_security_webauthn._placeholders import PLACEHOLDER_USER_HANDLE
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception import CredentialAlreadyRegisteredError, InvalidDataError
from xtr_security_webauthn.model.credential_record import CredentialRecord
from xtr_security_webauthn.model.user_entity import UserEntity
from xtr_security_webauthn.repository import in_memory, orm

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable
    from contextlib import AbstractAsyncContextManager
    from datetime import datetime
    from pathlib import Path

    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )
    from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
        PublicKeyCredentialUserEntityRepositoryInterface,
    )

    type OpenRecords = Callable[
        [Path], AbstractAsyncContextManager[CredentialRecordRepositoryInterface]
    ]
    type OpenEntities = Callable[
        [Path], AbstractAsyncContextManager[PublicKeyCredentialUserEntityRepositoryInterface]
    ]

pytestmark = pytest.mark.anyio

#: How many callers are let loose on one compare-and-set at once.
_RACERS = 5


@asynccontextmanager
async def _held_records(tmp_path: Path) -> AsyncGenerator[CredentialRecordRepositoryInterface]:
    del tmp_path
    yield in_memory.CredentialRecordRepository()


@asynccontextmanager
async def _stored_records(tmp_path: Path) -> AsyncGenerator[CredentialRecordRepositoryInterface]:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        yield orm.CredentialRecordRepository(
            scope_factory, connection_registry, CONNECTION, CredentialRecord
        )


@asynccontextmanager
async def _held_entities(
    tmp_path: Path,
) -> AsyncGenerator[PublicKeyCredentialUserEntityRepositoryInterface]:
    del tmp_path
    yield in_memory.PublicKeyCredentialUserEntityRepository()


@asynccontextmanager
async def _stored_entities(
    tmp_path: Path,
) -> AsyncGenerator[PublicKeyCredentialUserEntityRepositoryInterface]:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        yield orm.PublicKeyCredentialUserEntityRepository(
            scope_factory, connection_registry, CONNECTION, UserEntity
        )


_RECORDS = [_held_records, _stored_records]
_ENTITIES = [_held_entities, _stored_entities]


async def _use(
    repository: CredentialRecordRepositoryInterface,
    record: CredentialRecordInterface,
    *,
    expected_usage_count: int = 0,
    challenge_digest: str = "first",
    sign_count: int = 5,
    used_at: datetime = NOW,
) -> bool:
    return await repository.record_usage(
        record,
        expected_usage_count=expected_usage_count,
        challenge_digest=challenge_digest,
        sign_count=sign_count,
        backup_state=True,
        uv_initialized=True,
        used_at=used_at,
    )


async def _found(
    repository: CredentialRecordRepositoryInterface, credential_id: bytes = CREDENTIAL_ID
) -> CredentialRecordInterface:
    found = await repository.find_one_by_credential_id(credential_id)
    assert found is not None
    return found


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_record_is_found_by_its_credential_id_as_it_was_saved(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record(label="Laptop"))

        found = await _found(repository)

        assert found.get_credential_id() == CREDENTIAL_ID
        assert found.get_user_handle() == HANDLE
        assert found.get_public_key() == b"cose-key"
        assert found.get_sign_count() == 4
        assert found.get_transports() == (
            AuthenticatorTransport.INTERNAL,
            AuthenticatorTransport.HYBRID,
        )
        assert found.get_aaguid() == AAGUID
        assert found.get_attestation_format() == "packed"
        assert found.get_attestation_type() is AttestationType.BASIC
        assert found.is_attestation_trusted() is True
        assert found.get_trust_path() == (b"\x30\x01", b"\x30\x02")
        assert (found.is_backup_eligible(), found.is_backed_up()) == (True, False)
        assert found.is_uv_initialized() is True
        assert found.is_discoverable() is True
        assert found.get_rp_id() == "example.com"
        assert found.get_label() == "Laptop"
        assert found.get_created_at() == EARLIER
        assert found.get_last_used_at() is None
        assert found.get_usage_count() == 0
        assert found.get_last_challenge_digest() is None


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_an_unknown_credential_id_finds_nothing(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())

        assert await repository.find_one_by_credential_id(b"\xbb" * 16) is None


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_users_records_are_found_by_their_entity_oldest_first(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record(b"\x0b" * 16, created_at=NOW))
        await repository.save_credential_record(a_credential_record(b"\x0a" * 16))
        await repository.save_credential_record(
            a_credential_record(b"\x0c" * 16, user_handle=OTHER_HANDLE)
        )

        found = await repository.find_all_for_user_entity(a_user_entity())

        assert [record.get_credential_id() for record in found] == [b"\x0a" * 16, b"\x0b" * 16]


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_the_placeholder_handle_finds_no_record(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())

        found = await repository.find_all_for_user_entity(BareUserEntity(PLACEHOLDER_USER_HANDLE))

        assert list(found) == []


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_credential_id_registered_already_is_refused_whoever_registers_it(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())

        with pytest.raises(CredentialAlreadyRegisteredError):
            await repository.save_credential_record(a_credential_record(user_handle=OTHER_HANDLE))

        assert (await _found(repository)).get_user_handle() == HANDLE


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_of_registrations_let_loose_together_with_one_id_one_is_stored(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        saved = await asyncio.gather(
            *(
                repository.save_credential_record(a_credential_record(user_handle=bytes([n]) * 32))
                for n in range(1, _RACERS + 1)
            ),
            return_exceptions=True,
        )

        refused = [outcome for outcome in saved if outcome is not None]
        assert len(refused) == _RACERS - 1
        assert all(isinstance(outcome, CredentialAlreadyRegisteredError) for outcome in refused)


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_use_is_recorded_once_for_the_count_it_was_decided_on(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())
        one = await _found(repository)
        other = await _found(repository)

        # The clock frozen: both uses carry one instant, and only the count tells them apart.
        uses = [
            await _use(repository, one, challenge_digest="first"),
            await _use(repository, other, challenge_digest="second"),
        ]
        found = await _found(repository)

        assert uses == [True, False]
        assert found.get_usage_count() == 1
        assert found.get_last_challenge_digest() == "first"
        assert found.get_sign_count() == 5
        assert (found.is_backed_up(), found.is_uv_initialized()) == (True, True)
        assert found.get_last_used_at() == NOW
        assert one.get_usage_count() == 1


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_of_uses_let_loose_together_exactly_one_is_recorded(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())
        read = await _found(repository)

        uses = await asyncio.gather(
            *(_use(repository, read, challenge_digest=f"challenge-{n}") for n in range(_RACERS))
        )

        assert sorted(uses) == [False] * (_RACERS - 1) + [True]
        assert (await _found(repository)).get_usage_count() == 1


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_the_challenge_accepted_last_is_refused_and_changes_nothing(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())
        assert await _use(repository, await _found(repository), challenge_digest="first")

        replayed = await _use(
            repository,
            await _found(repository),
            expected_usage_count=1,
            challenge_digest="first",
            sign_count=9,
            used_at=LATER,
        )
        found = await _found(repository)

        assert replayed is False
        assert found.get_usage_count() == 1
        assert found.get_sign_count() == 5
        assert found.get_last_used_at() == NOW


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_use_of_a_record_not_stored_is_not_recorded(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        assert await _use(repository, a_credential_record()) is False


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_label_is_updated_alone_composed_and_trimmed(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record(label="Phone"))
        read = await _found(repository)

        updated = await repository.update_label(read, "  Laptop ")
        found = await _found(repository)

        assert updated is True
        assert found.get_label() == "Laptop"
        assert read.get_label() == "Laptop"
        assert found.get_sign_count() == 4


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_label_breaking_the_rules_is_refused_and_changes_nothing(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record(label="Phone"))

        with pytest.raises(InvalidDataError, match="label"):
            _ = await repository.update_label(await _found(repository), "Phone\u200b")

        assert (await _found(repository)).get_label() == "Phone"


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_label_update_and_a_use_racing_lose_neither_write(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record(label="Phone"))
        renamed = await _found(repository)
        used = await _found(repository)

        outcomes = await asyncio.gather(
            repository.update_label(renamed, "Laptop"), _use(repository, used)
        )
        found = await _found(repository)

        assert outcomes == [True, True]
        assert found.get_label() == "Laptop"
        assert found.get_usage_count() == 1


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_use_after_a_label_update_read_before_it_keeps_the_label(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record(label="Phone"))
        stale = await _found(repository)

        assert await repository.update_label(await _found(repository), "Laptop")
        assert await _use(repository, stale)

        assert (await _found(repository)).get_label() == "Laptop"


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_label_update_of_a_record_held_under_another_handle_changes_nothing(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record(label="Phone"))

        updated = await repository.update_label(
            a_credential_record(user_handle=OTHER_HANDLE), "Mine now"
        )

        assert updated is False
        assert (await _found(repository)).get_label() == "Phone"


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_label_update_of_a_record_gone_is_false(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        assert await repository.update_label(a_credential_record(), "Laptop") is False


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_record_removed_is_gone_and_removing_it_again_is_false(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())
        read = await _found(repository)

        removed = await repository.remove_credential_record(read)

        assert removed is True
        assert await repository.find_one_by_credential_id(CREDENTIAL_ID) is None
        assert await repository.remove_credential_record(read) is False


@pytest.mark.parametrize("open_records", _RECORDS)
async def test_a_record_held_under_another_handle_is_not_removed(
    tmp_path: Path, open_records: OpenRecords
) -> None:
    async with open_records(tmp_path) as repository:
        await repository.save_credential_record(a_credential_record())

        removed = await repository.remove_credential_record(
            a_credential_record(user_handle=OTHER_HANDLE)
        )

        assert removed is False
        assert await repository.find_one_by_credential_id(CREDENTIAL_ID) is not None


@pytest.mark.parametrize("open_entities", _ENTITIES)
async def test_an_entity_is_found_by_its_realm_and_user_and_by_its_handle(
    tmp_path: Path, open_entities: OpenEntities
) -> None:
    async with open_entities(tmp_path) as repository:
        assert await repository.save_user_entity(a_user_entity(display_name="Ada Lovelace"))

        by_user = await repository.find_one_by_user_identifier("default", "ada")
        by_handle = await repository.find_one_by_user_handle(HANDLE)

        assert by_user is not None
        assert by_handle is not None
        for found in (by_user, by_handle):
            assert found.get_user_handle() == HANDLE
            assert (found.get_realm(), found.get_user_identifier()) == ("default", "ada")
            assert found.get_display_name() == "Ada Lovelace"
            assert found.get_created_at() == EARLIER


@pytest.mark.parametrize("open_entities", _ENTITIES)
async def test_an_entity_is_found_in_its_own_realm_only(
    tmp_path: Path, open_entities: OpenEntities
) -> None:
    async with open_entities(tmp_path) as repository:
        assert await repository.save_user_entity(a_user_entity(realm="admin"))

        assert await repository.find_one_by_user_identifier("default", "ada") is None
        assert await repository.find_one_by_user_handle(OTHER_HANDLE) is None


@pytest.mark.parametrize("open_entities", _ENTITIES)
async def test_a_user_holding_an_entity_already_gets_no_second(
    tmp_path: Path, open_entities: OpenEntities
) -> None:
    async with open_entities(tmp_path) as repository:
        assert await repository.save_user_entity(a_user_entity())

        again = await repository.save_user_entity(a_user_entity(user_handle=OTHER_HANDLE))
        found = await repository.find_one_by_user_identifier("default", "ada")

        assert again is False
        assert found is not None
        assert found.get_user_handle() == HANDLE
        assert await repository.find_one_by_user_handle(OTHER_HANDLE) is None


@pytest.mark.parametrize("open_entities", _ENTITIES)
async def test_a_handle_held_already_is_not_given_to_another_user(
    tmp_path: Path, open_entities: OpenEntities
) -> None:
    async with open_entities(tmp_path) as repository:
        assert await repository.save_user_entity(a_user_entity())

        assert await repository.save_user_entity(a_user_entity("bob")) is False
        assert await repository.find_one_by_user_identifier("default", "bob") is None


@pytest.mark.parametrize("open_entities", _ENTITIES)
async def test_of_entities_saved_together_for_one_user_exactly_one_is_kept(
    tmp_path: Path, open_entities: OpenEntities
) -> None:
    async with open_entities(tmp_path) as repository:
        saved = await asyncio.gather(
            *(
                repository.save_user_entity(a_user_entity(user_handle=bytes([n]) * 32))
                for n in range(1, _RACERS + 1)
            )
        )

        assert sorted(saved) == [False] * (_RACERS - 1) + [True]


@pytest.mark.parametrize("open_entities", _ENTITIES)
@pytest.mark.parametrize(
    "entity",
    [BareUserEntity(PLACEHOLDER_USER_HANDLE), BareUserEntity(PLACEHOLDER_USER_HANDLE, "bob")],
    ids=["bare", "bare-other-user"],
)
async def test_an_entity_carrying_the_placeholder_is_refused_whatever_its_class(
    tmp_path: Path, open_entities: OpenEntities, entity: BareUserEntity
) -> None:
    async with open_entities(tmp_path) as repository:
        with pytest.raises(InvalidDataError, match="placeholder"):
            _ = await repository.save_user_entity(entity)

        assert await repository.find_one_by_user_handle(PLACEHOLDER_USER_HANDLE) is None


@pytest.mark.parametrize("open_entities", _ENTITIES)
async def test_an_entity_removed_is_gone_and_removing_it_again_is_no_error(
    tmp_path: Path, open_entities: OpenEntities
) -> None:
    async with open_entities(tmp_path) as repository:
        assert await repository.save_user_entity(a_user_entity())
        found = await repository.find_one_by_user_handle(HANDLE)
        assert found is not None

        await repository.remove_user_entity(found)
        await repository.remove_user_entity(found)

        assert await repository.find_one_by_user_handle(HANDLE) is None
        assert await repository.find_one_by_user_identifier("default", "ada") is None

"""A signed-in user's passkeys: listed, renamed and removed."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_lock import InMemoryStore, LockFactory
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.event.factor_changed_event import FactorChangedEvent
from xtr_security_http.util import base64url

from tests.support.announcements import Announcements
from tests.support.records import (
    AAGUID,
    CREDENTIAL_ID,
    HANDLE,
    a_credential_record,
    a_user_entity,
)
from tests.unit.options_storage._items import a_login_item
from xtr_security_webauthn.current_user_entity_guesser import CurrentUserEntityGuesser
from xtr_security_webauthn.enrollment.passkey_inventory import PasskeyInventory
from xtr_security_webauthn.enrollment.passkey_removal import PasskeyRemoval
from xtr_security_webauthn.options_storage._session_items import PENDING_KEY
from xtr_security_webauthn.password_alternative_sign_in_checker import (
    PasswordAlternativeSignInChecker,
)
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

if TYPE_CHECKING:
    from collections.abc import Sequence
    from uuid import UUID

    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.aaguid_name_provider_interface import AaguidNameProviderInterface
    from xtr_security_webauthn.alternative_sign_in_checker_interface import (
        AlternativeSignInCheckerInterface,
    )
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface
    from xtr_security_webauthn.model.user_entity_interface import UserEntityInterface
    from xtr_security_webauthn.repository.credential_record_repository_interface import (
        CredentialRecordRepositoryInterface,
    )

pytestmark = pytest.mark.anyio

_OTHER_ID = b"\xbb" * 16
_PASSWORDLESS = InMemoryUser("ada")
_WITH_PASSWORD = InMemoryUser("ada", "hashed-password")


@final
class _Names:
    async def name_of(self, aaguid: UUID) -> str | None:
        return "Password manager" if aaguid == AAGUID else None


@final
class _Answering:
    def __init__(self, answer: bool) -> None:
        self.answer = answer
        self.asked: list[tuple[str, str]] = []

    async def can_sign_in_without_passkeys(self, user: UserInterface, realm: str) -> bool:
        self.asked.append((user.get_user_identifier(), realm))
        return self.answer


@final
class _Bench:
    def __init__(
        self,
        *,
        checker: AlternativeSignInCheckerInterface | None = None,
        names: AaguidNameProviderInterface | None = None,
    ) -> None:
        self.entities = in_memory.PublicKeyCredentialUserEntityRepository()
        self.records = in_memory.CredentialRecordRepository()
        self.announcements = Announcements(FactorChangedEvent)
        self.inventory = PasskeyInventory(
            self.entities,
            self.records,
            CurrentUserEntityGuesser(self.entities, UserEntityGenerator()),
            checker if checker is not None else PasswordAlternativeSignInChecker(),
            LockFactory(InMemoryStore()),
            self.announcements.dispatcher,
            rp_id="testserver",
            aaguid_name_provider=names,
        )

    async def holding(self, *credential_ids: bytes) -> _Bench:
        assert await self.entities.save_user_entity(a_user_entity())
        for credential_id in credential_ids:
            await self.records.save_credential_record(
                a_credential_record(credential_id, label=f"key {credential_id[0]}")
            )
        return self


# Listed


async def test_a_user_holding_no_entity_lists_nothing_and_signals_nothing() -> None:
    bench = _Bench()

    listing = await bench.inventory.listing("default", _PASSWORDLESS, current=None)

    assert listing == {"passkeys": [], "signal": None}
    assert await bench.inventory.passkeys("default", _PASSWORDLESS) == ()


async def test_each_passkey_is_listed_without_its_key_count_or_attestation() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)

    listing = await bench.inventory.listing("default", _PASSWORDLESS, current=None)

    passkeys = listing["passkeys"]
    assert isinstance(passkeys, list)
    assert passkeys == [
        {
            "id": base64url(CREDENTIAL_ID),
            "label": "key 170",
            "created_at": a_credential_record().get_created_at().isoformat(),
            "last_used_at": None,
            "aaguid": str(AAGUID),
            "provider_name": None,
            "syncable": True,
            "synced": False,
            "transports": ["internal", "hybrid"],
            "current": False,
        }
    ]


async def test_the_passkey_this_sign_in_used_is_marked_current() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID, _OTHER_ID)

    listing = await bench.inventory.listing("default", _PASSWORDLESS, current=base64url(_OTHER_ID))

    passkeys = cast("list[dict[str, object]]", listing["passkeys"])
    assert [entry["current"] for entry in passkeys] == [False, True]


async def test_a_provider_is_named_only_by_the_application_s_provider() -> None:
    bench = await _Bench(names=_Names()).holding(CREDENTIAL_ID)

    listing = await bench.inventory.listing("default", _PASSWORDLESS, current=None)

    passkeys = cast("list[dict[str, object]]", listing["passkeys"])
    assert passkeys[0]["provider_name"] == "Password manager"


async def test_the_signal_block_names_the_user_now_and_every_passkey_accepted() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID, _OTHER_ID)

    listing = await bench.inventory.listing("default", InMemoryUser("ada"), current=None)

    assert listing["signal"] == {
        "rp_id": "testserver",
        "user_id": base64url(HANDLE),
        "name": "ada",
        "display_name": "ada",
        "all_accepted_credential_ids": [base64url(CREDENTIAL_ID), base64url(_OTHER_ID)],
    }


async def test_a_user_of_another_realm_lists_nothing_here() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)

    assert await bench.inventory.passkeys("staff", _PASSWORDLESS) == ()


# Renamed


async def test_a_passkey_of_the_user_is_renamed_alone() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)

    assert await bench.inventory.rename("default", _PASSWORDLESS, CREDENTIAL_ID, "Phone")

    stored = await bench.records.find_one_by_credential_id(CREDENTIAL_ID)
    assert stored is not None
    assert stored.get_label() == "Phone"
    assert bench.announcements.events == []


async def test_a_passkey_of_another_user_or_unknown_is_not_renamed() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)
    await bench.records.save_credential_record(
        a_credential_record(_OTHER_ID, user_handle=b"\x09" * 32, label="theirs")
    )

    assert not await bench.inventory.rename("default", _PASSWORDLESS, _OTHER_ID, "Mine")
    assert not await bench.inventory.rename("default", _PASSWORDLESS, b"\xcc" * 16, "Mine")
    assert not await bench.inventory.rename("default", InMemoryUser("grace"), CREDENTIAL_ID, "X")

    stored = await bench.records.find_one_by_credential_id(_OTHER_ID)
    assert stored is not None
    assert stored.get_label() == "theirs"


# Removed


async def test_a_passkey_beside_another_is_removed() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID, _OTHER_ID)

    removal = await bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID)

    assert removal.outcome == "removed"
    assert removal.last_passkey is False
    assert removal.record is not None
    assert removal.record.get_credential_id() == CREDENTIAL_ID
    assert await bench.records.find_one_by_credential_id(CREDENTIAL_ID) is None
    assert await bench.entities.find_one_by_user_identifier("default", "ada") is not None


async def test_a_passkey_removed_is_announced_as_removed_for_the_user_and_realm() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID, _OTHER_ID)

    _ = await bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID)

    (event,) = bench.announcements.events
    assert isinstance(event, FactorChangedEvent)
    assert (
        event.get_user().get_user_identifier(),
        event.get_realm(),
        event.get_kind(),
        event.get_change(),
    ) == ("ada", "default", "passkey", "removed")


async def test_the_last_passkey_of_a_user_without_a_password_is_kept() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)

    removal = await bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID)

    assert removal == PasskeyRemoval("last_sign_in_method")
    assert await bench.records.find_one_by_credential_id(CREDENTIAL_ID) is not None
    assert bench.announcements.events == []


async def test_a_removal_keeping_no_last_way_in_takes_the_last_and_announces_it() -> None:
    checker = _Answering(answer=False)
    bench = await _Bench(checker=checker).holding(CREDENTIAL_ID)

    removal = await bench.inventory.remove(
        "default", _PASSWORDLESS, CREDENTIAL_ID, keep_last_way_in=False
    )

    assert (removal.outcome, removal.last_passkey) == ("removed", True)
    assert await bench.records.find_one_by_credential_id(CREDENTIAL_ID) is None
    assert checker.asked == []
    assert len(bench.announcements.events) == 1


async def test_the_last_passkey_of_a_user_with_a_password_is_removed_and_said_last() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)

    removal = await bench.inventory.remove("default", _WITH_PASSWORD, CREDENTIAL_ID)

    assert removal.outcome == "removed"
    assert removal.last_passkey is True


@pytest.mark.parametrize("answer", [True, False])
async def test_a_replaced_checker_decides_the_last_passkey(answer: bool) -> None:
    checker = _Answering(answer)
    bench = await _Bench(checker=checker).holding(CREDENTIAL_ID)

    removal = await bench.inventory.remove("staff", _PASSWORDLESS, CREDENTIAL_ID)
    assert removal.outcome == "not_found"

    removal = await bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID)

    assert removal.outcome == ("removed" if answer else "last_sign_in_method")
    assert checker.asked == [("ada", "default")]


async def test_a_passkey_beside_another_never_asks_the_checker() -> None:
    checker = _Answering(answer=False)
    bench = await _Bench(checker=checker).holding(CREDENTIAL_ID, _OTHER_ID)

    _ = await bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID)

    assert checker.asked == []


async def test_a_passkey_of_another_user_or_unknown_is_not_found() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)
    await bench.records.save_credential_record(
        a_credential_record(_OTHER_ID, user_handle=b"\x09" * 32)
    )

    theirs = await bench.inventory.remove("default", _WITH_PASSWORD, _OTHER_ID)
    unknown = await bench.inventory.remove("default", _WITH_PASSWORD, b"\xcc" * 16)
    stranger = await bench.inventory.remove("default", InMemoryUser("grace", "x"), CREDENTIAL_ID)

    assert [theirs.outcome, unknown.outcome, stranger.outcome] == ["not_found"] * 3
    assert await bench.records.find_one_by_credential_id(_OTHER_ID) is not None
    assert bench.announcements.events == []


async def test_the_last_two_passkeys_removed_at_once_leave_one() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID, _OTHER_ID)

    removals = await asyncio.gather(
        bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID),
        bench.inventory.remove("default", _PASSWORDLESS, _OTHER_ID),
    )

    assert sorted(removal.outcome for removal in removals) == ["last_sign_in_method", "removed"]
    assert len(await bench.inventory.passkeys("default", _PASSWORDLESS)) == 1


@final
class _CheckingRecords:
    """The records store, reading the session's pending items when a record is removed."""

    def __init__(self, records: in_memory.CredentialRecordRepository, session: Session) -> None:
        self._records = records
        self._session = session
        self.pending_at_delete: object = None

    async def find_all_for_user_entity(
        self, user_entity: UserEntityInterface
    ) -> Sequence[CredentialRecordInterface]:
        return await self._records.find_all_for_user_entity(user_entity)

    async def remove_credential_record(self, record: CredentialRecordInterface) -> bool:
        self.pending_at_delete = await self._session.get(PENDING_KEY)
        return await self._records.remove_credential_record(record)


async def test_the_sessions_pending_ceremonies_go_before_the_record_inside_the_lock() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID, _OTHER_ID)
    session = Session(MemorySessionStorage())
    await session.set(PENDING_KEY, [a_login_item().to_json()])
    records = _CheckingRecords(bench.records, session)
    inventory = PasskeyInventory(
        bench.entities,
        cast("CredentialRecordRepositoryInterface", cast("object", records)),
        CurrentUserEntityGuesser(bench.entities, UserEntityGenerator()),
        PasswordAlternativeSignInChecker(),
        LockFactory(InMemoryStore()),
        bench.announcements.dispatcher,
        rp_id="testserver",
    )

    removal = await inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID, session=session)

    assert removal.outcome == "removed"
    assert records.pending_at_delete == []
    assert await session.get(PENDING_KEY) == []


async def test_a_refused_removal_keeps_the_sessions_pending_ceremonies() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)
    session = Session(MemorySessionStorage())
    document = a_login_item().to_json()
    await session.set(PENDING_KEY, [document])

    removal = await bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID, session=session)

    assert removal.outcome == "last_sign_in_method"
    assert await session.get(PENDING_KEY) == [document]

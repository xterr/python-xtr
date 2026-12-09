"""A signed-in user's passkeys: listed, renamed and removed."""

from __future__ import annotations

import asyncio
from typing import TYPE_CHECKING, cast, final

import pytest
from xtr_lock import InMemoryStore, LockFactory
from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.support.records import (
    AAGUID,
    CREDENTIAL_ID,
    HANDLE,
    a_credential_record,
    a_user_entity,
)
from xtr_security_webauthn._base64url import base64url
from xtr_security_webauthn.current_user_entity_guesser import CurrentUserEntityGuesser
from xtr_security_webauthn.enrollment.passkey_inventory import PasskeyInventory
from xtr_security_webauthn.enrollment.passkey_removal import PasskeyRemoval
from xtr_security_webauthn.password_alternative_sign_in_checker import (
    PasswordAlternativeSignInChecker,
)
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator

if TYPE_CHECKING:
    from uuid import UUID

    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_webauthn.aaguid_name_provider_interface import AaguidNameProviderInterface
    from xtr_security_webauthn.alternative_sign_in_checker_interface import (
        AlternativeSignInCheckerInterface,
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
        self.inventory = PasskeyInventory(
            self.entities,
            self.records,
            CurrentUserEntityGuesser(self.entities, UserEntityGenerator()),
            checker if checker is not None else PasswordAlternativeSignInChecker(),
            LockFactory(InMemoryStore()),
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


async def test_the_last_passkey_of_a_user_without_a_password_is_kept() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID)

    removal = await bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID)

    assert removal == PasskeyRemoval("last_sign_in_method")
    assert await bench.records.find_one_by_credential_id(CREDENTIAL_ID) is not None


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


async def test_the_last_two_passkeys_removed_at_once_leave_one() -> None:
    bench = await _Bench().holding(CREDENTIAL_ID, _OTHER_ID)

    removals = await asyncio.gather(
        bench.inventory.remove("default", _PASSWORDLESS, CREDENTIAL_ID),
        bench.inventory.remove("default", _PASSWORDLESS, _OTHER_ID),
    )

    assert sorted(removal.outcome for removal in removals) == ["last_sign_in_method", "removed"]
    assert len(await bench.inventory.passkeys("default", _PASSWORDLESS)) == 1

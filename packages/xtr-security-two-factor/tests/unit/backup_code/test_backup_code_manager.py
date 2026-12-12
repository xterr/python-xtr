"""Issuing backup codes kept as hashes, and spending one at most once."""

from __future__ import annotations

import asyncio
import base64
import re
from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final, final, override

import pytest
from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_password_hasher import PlaintextPasswordHasher, create_auto_password_hasher
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.app_models import AppBackupCode
from tests.support.sign_in import a_user
from xtr_security_two_factor.backup_code.backup_code_manager import BackupCodeManager
from xtr_security_two_factor.exception import InvalidArgumentError
from xtr_security_two_factor.model.backup_code import BackupCode
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_password_hasher import PasswordHasherInterface

    from xtr_security_two_factor.model.abstract_backup_code import AbstractBackupCode

pytestmark = pytest.mark.anyio

#: Where the clock of these tests stands.
_NOW: Final = datetime(2026, 12, 8, 9, 30, tzinfo=UTC)

#: What a code looks like as it is shown: four groups of four base32 characters.
_SHOWN: Final = re.compile(r"[A-Z2-7]{4}-[A-Z2-7]{4}-[A-Z2-7]{4}-[A-Z2-7]{4}")


@final
class _Counting:
    """Hashes as the plaintext hasher does, and counts the hashes a code was checked against."""

    def __init__(self) -> None:
        self._hasher = PlaintextPasswordHasher()
        self.verified = 0

    def hash(self, plain_password: str) -> str:
        return self._hasher.hash(plain_password)

    def verify(self, hashed_password: str, plain_password: str) -> bool:
        self.verified += 1
        return self._hasher.verify(hashed_password, plain_password)

    def needs_rehash(self, hashed_password: str) -> bool:
        return self._hasher.needs_rehash(hashed_password)

    @override
    def __repr__(self) -> str:
        return f"_Counting(verified={self.verified})"


def _manager(
    repository: BackupCodeRepository | None = None,
    hasher: PasswordHasherInterface | None = None,
    *,
    count: int = 10,
    code_class: type[AbstractBackupCode] = BackupCode,
    announcements: Announcements | None = None,
) -> BackupCodeManager:
    return BackupCodeManager(
        repository if repository is not None else BackupCodeRepository(),
        hasher if hasher is not None else PlaintextPasswordHasher(),
        (announcements or Announcements()).dispatcher,
        count=count,
        code_class=code_class,
        clock=MockClock(_NOW),
    )


async def test_a_set_has_ten_codes_by_default() -> None:
    assert len(await _manager().generate(a_user())) == 10


async def test_a_set_has_the_number_of_codes_asked_for() -> None:
    assert len(await _manager(count=3).generate(a_user())) == 3


async def test_each_code_is_shown_in_four_groups_of_four_base32_characters() -> None:
    codes = await _manager().generate(a_user())

    assert all(_SHOWN.fullmatch(code) for code in codes)


async def test_each_code_is_80_random_bits() -> None:
    codes = await _manager().generate(a_user())

    assert all(len(base64.b32decode(code.replace("-", ""))) == 10 for code in codes)


async def test_the_codes_of_a_set_are_all_different() -> None:
    codes = await _manager(count=50).generate(a_user())

    assert len(set(codes)) == 50


async def test_two_sets_share_no_code() -> None:
    manager = _manager()

    first, second = await manager.generate(a_user()), await manager.generate(a_user())

    assert not set(first) & set(second)


async def test_only_the_hash_of_a_code_is_kept() -> None:
    repository = BackupCodeRepository()

    codes = await _manager(repository, create_auto_password_hasher(), count=1).generate(a_user())

    [stored] = await repository.find_unused("default", "ada")
    assert stored.get_code_hash().startswith("$argon2id$")
    assert codes[0].replace("-", "") not in stored.get_code_hash()


async def test_the_codes_are_kept_in_the_realm_named_as_the_class_configured() -> None:
    repository = BackupCodeRepository()

    _ = await _manager(repository, count=2, code_class=AppBackupCode).generate(
        a_user(),
        realm="staff",
    )

    stored = await repository.find_unused("staff", "ada")
    assert len(stored) == 2
    assert all(isinstance(code, AppBackupCode) for code in stored)
    assert all(code.get_created_at() == _NOW for code in stored)
    assert await repository.find_unused("default", "ada") == ()


async def test_issuing_a_set_replaces_every_code_the_user_had() -> None:
    manager = _manager()
    first = await manager.generate(a_user())

    _ = await manager.generate(a_user())

    assert not await manager.is_backup_code(a_user(), first[0])


async def test_a_code_of_the_set_is_one_of_the_users() -> None:
    manager = _manager()
    codes = await manager.generate(a_user())

    assert await manager.is_backup_code(a_user(), codes[3])


async def test_telling_a_code_apart_spends_nothing() -> None:
    manager = _manager()
    codes = await manager.generate(a_user())

    _ = await manager.is_backup_code(a_user(), codes[0])

    assert await manager.remaining(a_user()) == 10


async def test_a_code_of_another_user_is_not_one_of_the_users() -> None:
    manager = _manager()
    codes = await manager.generate(a_user("eve"))

    assert not await manager.is_backup_code(a_user(), codes[0])


async def test_a_code_is_spent_once() -> None:
    manager = _manager()
    codes = await manager.generate(a_user())

    first = await manager.invalidate_backup_code(a_user(), codes[0])
    again = await manager.invalidate_backup_code(a_user(), codes[0])

    assert (first, again) == (True, False)
    assert not await manager.is_backup_code(a_user(), codes[0])


async def test_spending_a_code_records_when() -> None:
    repository = BackupCodeRepository()
    manager = _manager(repository, count=1)
    codes = await manager.generate(a_user())
    [stored] = await repository.find_unused("default", "ada")

    _ = await manager.invalidate_backup_code(a_user(), codes[0])

    assert stored.get_used_at() == _NOW


async def test_of_two_sign_ins_spending_one_code_at_once_exactly_one_does() -> None:
    manager = _manager()
    codes = await manager.generate(a_user())

    outcomes = await asyncio.gather(
        manager.invalidate_backup_code(a_user(), codes[0]),
        manager.invalidate_backup_code(a_user(), codes[0]),
    )

    assert sorted(outcomes) == [False, True]


async def test_a_wrong_code_spends_nothing() -> None:
    manager = _manager()
    _ = await manager.generate(a_user())

    assert not await manager.invalidate_backup_code(a_user(), "AAAA-AAAA-AAAA-AAAA")
    assert await manager.remaining(a_user()) == 10


def _lower_case(code: str) -> str:
    return code.lower()


def _without_dashes(code: str) -> str:
    return code.replace("-", "")


def _spaced(code: str) -> str:
    return code.replace("-", " ")


def _padded(code: str) -> str:
    return f"  {code.replace('-', '').lower()}\t"


@pytest.mark.parametrize(
    "typed",
    [_lower_case, _without_dashes, _spaced, _padded],
    ids=["lower-case", "no-dashes", "spaces", "padded"],
)
async def test_a_code_is_read_however_it_is_typed(typed: Callable[[str], str]) -> None:
    manager = _manager()
    codes = await manager.generate(a_user())

    assert await manager.invalidate_backup_code(a_user(), typed(codes[0]))


@pytest.mark.parametrize("typed", ["123456", "", "AAAA-AAAA-AAAA-AAA1", "AAAA-AAAA-AAAA-AAAAA"])
async def test_text_that_is_no_code_is_turned_away_before_any_hash_is_checked(typed: str) -> None:
    hasher = _Counting()
    manager = _manager(hasher=hasher)
    _ = await manager.generate(a_user())

    assert not await manager.invalidate_backup_code(a_user(), typed)
    assert hasher.verified == 0


async def test_checking_a_code_stops_at_the_first_hash_it_matches() -> None:
    hasher = _Counting()
    manager = _manager(hasher=hasher)
    codes = await manager.generate(a_user())

    _ = await manager.is_backup_code(a_user(), codes[0])

    assert hasher.verified == 1


async def test_a_user_issued_nothing_has_nothing_to_check() -> None:
    hasher = _Counting()

    assert not await _manager(hasher=hasher).is_backup_code(a_user(), "AAAA-AAAA-AAAA-AAAA")
    assert hasher.verified == 0


async def test_the_codes_left_are_counted() -> None:
    manager = _manager()
    codes = await manager.generate(a_user())
    _ = await manager.invalidate_backup_code(a_user(), codes[0])
    _ = await manager.invalidate_backup_code(a_user(), codes[1])

    assert await manager.remaining(a_user()) == 8


async def test_a_user_issued_nothing_has_no_code_left() -> None:
    assert await _manager().remaining(a_user()) == 0


async def test_the_codes_are_spent_in_their_own_realm() -> None:
    manager = _manager()
    codes = await manager.generate(a_user(), realm="staff")

    assert not await manager.invalidate_backup_code(a_user(), codes[0])
    assert await manager.invalidate_backup_code(a_user(), codes[0], realm="staff")
    assert await manager.remaining(a_user(), realm="staff") == 9


def test_a_set_of_no_code_is_refused() -> None:
    with pytest.raises(InvalidArgumentError, match="one code at least"):
        _ = _manager(count=0)


def test_its_text_form_names_the_size_of_a_set() -> None:
    assert repr(_manager(count=8)) == "BackupCodeManager(count=8)"


def test_a_manager_built_with_nothing_more_issues_ten_codes_a_set() -> None:
    manager = BackupCodeManager(
        BackupCodeRepository(), PlaintextPasswordHasher(), EventDispatcher()
    )

    assert repr(manager) == "BackupCodeManager(count=10)"


async def test_issuing_a_set_announces_the_codes_enrolled() -> None:
    announcements = Announcements(FactorChangedEvent)

    _ = await _manager(announcements=announcements).generate(a_user(), realm="staff")

    assert announcements.factor_changes() == [("ada", "staff", "backup_codes", "enrolled", None)]


async def test_spending_a_code_announces_no_change() -> None:
    announcements = Announcements(FactorChangedEvent)
    manager = _manager(announcements=announcements)
    codes = await manager.generate(a_user())
    announcements.events.clear()

    _ = await manager.invalidate_backup_code(a_user(), codes[0])

    assert announcements.events == []

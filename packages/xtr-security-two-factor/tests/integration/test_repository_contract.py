"""The same behaviour, asserted against every repository the package ships.

A deployment swaps one persistence for another by changing one line of
configuration, so the repositories have to answer identically — not only in
the shape of their methods, which a protocol already holds them to, but in what
they do: what a second enrolment of a user does to the first, which caller wins
a race for a time step, a backup code or a validator, and the boundary at which
a trust counts as ended. Every assertion below runs against each
implementation; the stores an application answers for itself in the test
support run beside them, since they delegate to the shipped ones.

The stored repositories run against a real SQLite file, each read and write in
a unit of work of its own, as a deployment runs them; the application's own
classes, mapped on its own base, are the suite of
``tests/integration/test_application_models.py``.

The races are run twice over: once as two callers who both read before either
wrote — the window a compare-and-set closes — and once as callers let loose
together.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock

from tests.support.custom_repositories import (
    ApplicationBackupCodeStore,
    ApplicationTotpCredentialStore,
    ApplicationTrustedDeviceStore,
)
from tests.support.models import (
    EARLIER,
    LATER,
    NOW,
    a_backup_code,
    a_totp_credential,
    a_trusted_device,
)
from tests.support.orm import CONNECTION, stored
from xtr_security_two_factor.exception import InvalidArgumentError
from xtr_security_two_factor.model.backup_code import BackupCode
from xtr_security_two_factor.model.totp_credential import TotpCredential
from xtr_security_two_factor.model.trusted_device import TrustedDevice
from xtr_security_two_factor.repository import in_memory, orm

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable
    from contextlib import AbstractAsyncContextManager
    from pathlib import Path

    from xtr_security_two_factor.repository.backup_code_repository_interface import (
        BackupCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.totp_credential_repository_interface import (
        TotpCredentialRepositoryInterface,
    )
    from xtr_security_two_factor.repository.trusted_device_repository_interface import (
        TrustedDeviceRepositoryInterface,
    )

    type OpenTotpCredentials = Callable[
        [Path], AbstractAsyncContextManager[TotpCredentialRepositoryInterface]
    ]
    type OpenBackupCodes = Callable[
        [Path], AbstractAsyncContextManager[BackupCodeRepositoryInterface]
    ]
    type OpenTrustedDevices = Callable[
        [Path], AbstractAsyncContextManager[TrustedDeviceRepositoryInterface]
    ]

pytestmark = pytest.mark.anyio

#: How many callers are let loose on one compare-and-set at once.
_RACERS = 5


@asynccontextmanager
async def _held_totp_credentials(
    tmp_path: Path,
) -> AsyncGenerator[TotpCredentialRepositoryInterface]:
    del tmp_path
    yield in_memory.TotpCredentialRepository()


@asynccontextmanager
async def _own_totp_credentials(
    tmp_path: Path,
) -> AsyncGenerator[TotpCredentialRepositoryInterface]:
    del tmp_path
    yield ApplicationTotpCredentialStore()


@asynccontextmanager
async def _stored_totp_credentials(
    tmp_path: Path,
) -> AsyncGenerator[TotpCredentialRepositoryInterface]:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        yield orm.TotpCredentialRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            TotpCredential,
        )


@asynccontextmanager
async def _held_backup_codes(tmp_path: Path) -> AsyncGenerator[BackupCodeRepositoryInterface]:
    del tmp_path
    yield in_memory.BackupCodeRepository()


@asynccontextmanager
async def _own_backup_codes(tmp_path: Path) -> AsyncGenerator[BackupCodeRepositoryInterface]:
    del tmp_path
    yield ApplicationBackupCodeStore()


@asynccontextmanager
async def _stored_backup_codes(tmp_path: Path) -> AsyncGenerator[BackupCodeRepositoryInterface]:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        yield orm.BackupCodeRepository(scope_factory, connection_registry, CONNECTION, BackupCode)


@asynccontextmanager
async def _held_trusted_devices(
    tmp_path: Path,
) -> AsyncGenerator[TrustedDeviceRepositoryInterface]:
    del tmp_path
    yield in_memory.TrustedDeviceRepository(MockClock(NOW))


@asynccontextmanager
async def _own_trusted_devices(
    tmp_path: Path,
) -> AsyncGenerator[TrustedDeviceRepositoryInterface]:
    del tmp_path
    yield ApplicationTrustedDeviceStore(MockClock(NOW))


@asynccontextmanager
async def _stored_trusted_devices(
    tmp_path: Path,
) -> AsyncGenerator[TrustedDeviceRepositoryInterface]:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        yield orm.TrustedDeviceRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            TrustedDevice,
            MockClock(NOW),
        )


_TOTP_CREDENTIALS = [_held_totp_credentials, _own_totp_credentials, _stored_totp_credentials]
_BACKUP_CODES = [_held_backup_codes, _own_backup_codes, _stored_backup_codes]
_TRUSTED_DEVICES = [_held_trusted_devices, _own_trusted_devices, _stored_trusted_devices]


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_an_enrolment_is_found_by_its_realm_and_user(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(
            a_totp_credential(secret="sealed", created_at=EARLIER, confirmed_at=NOW),
        )
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_identifier() == "totp-1"
        assert found.get_secret() == "sealed"
        assert (found.get_algorithm(), found.get_digits(), found.get_period()) == ("sha1", 6, 30)
        assert found.get_created_at() == EARLIER
        assert found.get_confirmed_at() == NOW
        assert found.is_confirmed() is True


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_an_enrolment_begun_is_found_pending_and_never_as_the_one_a_sign_in_checks(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(secret="sealed"))
        pending = await repository.find_pending("default", "ada")

        assert await repository.find("default", "ada") is None
        assert pending is not None
        assert pending.get_identifier() == "totp-1"
        assert pending.get_secret() == "sealed"
        assert pending.is_confirmed() is False


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_user_who_enrolled_nothing_has_no_enrolment(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        assert await repository.find("default", "nobody") is None
        assert await repository.find_pending("default", "nobody") is None


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_an_enrolment_is_found_in_its_own_realm_only(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(realm="admin", confirmed_at=NOW))
        await repository.save(a_totp_credential("begun", realm="admin"))

        assert await repository.find("default", "ada") is None
        assert await repository.find_pending("default", "ada") is None


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_an_enrolment_confirmed_and_saved_again_is_the_one_a_sign_in_checks(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential())
        read = await repository.find_pending("default", "ada")
        assert read is not None

        await repository.save(read.confirm(NOW))
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_confirmed_at() == NOW
        assert await repository.find_pending("default", "ada") is None


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_second_enrolment_of_a_user_replaces_the_first(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential("first", confirmed_at=NOW))

        await repository.save(a_totp_credential("second", confirmed_at=NOW))
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_identifier() == "second"


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_second_enrolment_begun_replaces_the_first_begun(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential("first"))

        await repository.save(a_totp_credential("second"))
        pending = await repository.find_pending("default", "ada")

        assert pending is not None
        assert pending.get_identifier() == "second"


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_an_enrolment_begun_leaves_the_confirmed_one_in_place(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential("working", confirmed_at=EARLIER))

        await repository.save(a_totp_credential("new"))
        found = await repository.find("default", "ada")
        pending = await repository.find_pending("default", "ada")

        assert found is not None
        assert found.get_identifier() == "working"
        assert pending is not None
        assert pending.get_identifier() == "new"


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_confirming_an_enrolment_begun_replaces_the_confirmed_one(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential("working", confirmed_at=EARLIER))
        await repository.save(a_totp_credential("new"))
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        await repository.save(pending.confirm(NOW))
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_identifier() == "new"
        assert await repository.find_pending("default", "ada") is None


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_time_step_of_an_enrolment_begun_is_claimed_too(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential("working", confirmed_at=EARLIER))
        await repository.save(a_totp_credential("new"))
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        assert await repository.claim_time_step(pending, 100, NOW) is True
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_last_used_time_step() is None


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_removed_enrolment_is_gone(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None

        await repository.remove(read)

        assert await repository.find("default", "ada") is None


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_removing_an_enrolment_that_was_replaced_leaves_its_replacement(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        first = a_totp_credential("first", confirmed_at=NOW)
        await repository.save(first)
        await repository.save(a_totp_credential("second", confirmed_at=NOW))

        await repository.remove(first)
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_identifier() == "second"


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_removing_an_enrolment_never_stored_is_no_error(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.remove(a_totp_credential(confirmed_at=NOW))

        assert await repository.find("default", "ada") is None


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_time_step_is_claimed_once(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None

        assert await repository.claim_time_step(read, 100, NOW) is True
        assert await repository.claim_time_step(read, 100, NOW) is False


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_claim_records_the_step_and_when(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None

        _ = await repository.claim_time_step(read, 100, NOW)
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_last_used_time_step() == 100
        assert found.get_last_used_at() == NOW


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_claim_that_wins_is_recorded_on_the_enrolment_handed_in(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None

        _ = await repository.claim_time_step(read, 100, NOW)

        assert read.get_last_used_time_step() == 100
        assert read.get_last_used_at() == NOW


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_step_older_than_the_last_one_claimed_is_refused(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None
        _ = await repository.claim_time_step(read, 100, NOW)

        assert await repository.claim_time_step(read, 99, NOW) is False


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_later_step_is_claimed_after_an_earlier_one(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None
        _ = await repository.claim_time_step(read, 100, EARLIER)

        assert await repository.claim_time_step(read, 101, NOW) is True


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_step_of_an_enrolment_never_stored_is_not_claimed(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        never_stored = a_totp_credential(confirmed_at=NOW)

        assert await repository.claim_time_step(never_stored, 100, NOW) is False


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_a_step_of_a_replaced_enrolment_is_not_claimed(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        first = a_totp_credential("first", confirmed_at=NOW)
        await repository.save(first)
        await repository.save(a_totp_credential("second", confirmed_at=NOW))

        assert await repository.claim_time_step(first, 100, NOW) is False


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_of_two_callers_who_read_the_enrolment_only_one_claims_the_step(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        one = await repository.find("default", "ada")
        other = await repository.find("default", "ada")
        assert one is not None
        assert other is not None

        claims = [
            await repository.claim_time_step(one, 100, NOW),
            await repository.claim_time_step(other, 100, NOW),
        ]

        assert claims == [True, False]


@pytest.mark.parametrize("open_totp_credentials", _TOTP_CREDENTIALS)
async def test_of_callers_let_loose_together_exactly_one_claims_the_step(
    tmp_path: Path, open_totp_credentials: OpenTotpCredentials
) -> None:
    async with open_totp_credentials(tmp_path) as repository:
        await repository.save(a_totp_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None

        claims = await asyncio.gather(
            *(repository.claim_time_step(read, 100, NOW) for _ in range(_RACERS)),
        )

        assert sorted(claims) == [False] * (_RACERS - 1) + [True]


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_the_codes_issued_to_a_user_are_found_unspent(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all(
            "default",
            "ada",
            [a_backup_code("one", code_hash="hash-one"), a_backup_code("two")],
        )
        found = await repository.find_unused("default", "ada")

        assert sorted(code.get_identifier() for code in found) == ["one", "two"]
        assert {code.get_code_hash() for code in found} == {"hash-one", "hashed-code"}
        assert all(code.get_created_at() == NOW for code in found)


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_a_user_issued_nothing_has_no_code(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        assert list(await repository.find_unused("default", "nobody")) == []


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_issuing_codes_again_replaces_every_code_of_the_user(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all("default", "ada", [a_backup_code("one"), a_backup_code("two")])
        spent = (await repository.find_unused("default", "ada"))[0]
        _ = await repository.spend(spent, NOW)

        await repository.replace_all("default", "ada", [a_backup_code("three")])
        found = await repository.find_unused("default", "ada")

        assert [code.get_identifier() for code in found] == ["three"]


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_issuing_codes_leaves_other_users_and_realms_alone(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all(
            "default", "bob", [a_backup_code("bob", user_identifier="bob")]
        )
        await repository.replace_all("admin", "ada", [a_backup_code("admin", realm="admin")])

        await repository.replace_all("default", "ada", [a_backup_code("ada")])

        assert len(await repository.find_unused("default", "bob")) == 1
        assert len(await repository.find_unused("admin", "ada")) == 1


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_a_code_of_another_user_is_refused_among_the_codes_issued(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        with pytest.raises(InvalidArgumentError):
            await repository.replace_all(
                "default",
                "ada",
                [a_backup_code("ada"), a_backup_code("bob", user_identifier="bob")],
            )

        assert list(await repository.find_unused("default", "ada")) == []


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_a_code_is_spent_once(tmp_path: Path, open_backup_codes: OpenBackupCodes) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all("default", "ada", [a_backup_code()])
        code = (await repository.find_unused("default", "ada"))[0]

        assert await repository.spend(code, NOW) is True
        assert await repository.spend(code, NOW) is False


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_a_spent_code_is_no_longer_found_unspent(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all("default", "ada", [a_backup_code("one"), a_backup_code("two")])
        code = next(
            one
            for one in await repository.find_unused("default", "ada")
            if one.get_identifier() == "one"
        )

        _ = await repository.spend(code, NOW)
        found = await repository.find_unused("default", "ada")

        assert [one.get_identifier() for one in found] == ["two"]


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_a_spend_that_wins_is_recorded_on_the_code_handed_in(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all("default", "ada", [a_backup_code()])
        code = (await repository.find_unused("default", "ada"))[0]

        _ = await repository.spend(code, NOW)

        assert code.get_used_at() == NOW


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_a_code_never_stored_is_not_spent(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        assert await repository.spend(a_backup_code(), NOW) is False


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_of_two_callers_who_read_a_code_only_one_spends_it(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all("default", "ada", [a_backup_code()])
        one = (await repository.find_unused("default", "ada"))[0]
        other = (await repository.find_unused("default", "ada"))[0]

        spends = [await repository.spend(one, NOW), await repository.spend(other, NOW)]

        assert spends == [True, False]


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_of_callers_let_loose_together_exactly_one_spends_a_code(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all("default", "ada", [a_backup_code()])
        code = (await repository.find_unused("default", "ada"))[0]

        spends = await asyncio.gather(*(repository.spend(code, NOW) for _ in range(_RACERS)))

        assert sorted(spends) == [False] * (_RACERS - 1) + [True]


@pytest.mark.parametrize("open_backup_codes", _BACKUP_CODES)
async def test_every_code_of_a_user_is_forgotten_and_no_other(
    tmp_path: Path, open_backup_codes: OpenBackupCodes
) -> None:
    async with open_backup_codes(tmp_path) as repository:
        await repository.replace_all("default", "ada", [a_backup_code("ada")])
        await repository.replace_all(
            "default", "bob", [a_backup_code("bob", user_identifier="bob")]
        )

        await repository.remove_all("default", "ada")

        assert list(await repository.find_unused("default", "ada")) == []
        assert len(await repository.find_unused("default", "bob")) == 1


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_browser_is_found_by_its_identifier(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(label="Firefox on a laptop"))
        found = await repository.find("device-1")

        assert found is not None
        assert (found.get_realm(), found.get_user_identifier()) == ("default", "ada")
        assert found.get_firewall() == "main"
        assert found.get_token_hash() == "hash-1"
        assert found.get_previous_token_hash() is None
        assert found.get_factor_generation() == "generation-1"
        assert found.get_label() == "Firefox on a laptop"
        assert (found.get_created_at(), found.get_expires_at()) == (NOW, LATER)
        assert found.get_last_used_at() is None


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_an_unknown_browser_is_not_found(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        assert await repository.find("nope") is None


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_browser_saved_again_replaces_what_was_stored(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(label="before"))

        await repository.save(a_trusted_device(label="after"))
        found = await repository.find("device-1")

        assert found is not None
        assert found.get_label() == "after"


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_the_browsers_of_a_user_are_listed_in_their_realm(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device("laptop"))
        await repository.save(a_trusted_device("phone", created_at=NOW + timedelta(minutes=1)))
        await repository.save(a_trusted_device("bob's", user_identifier="bob"))
        await repository.save(a_trusted_device("admin", realm="admin"))

        listed = await repository.list("default", "ada")

        assert sorted(device.get_identifier() for device in listed) == ["laptop", "phone"]


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_removed_browser_is_gone(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device())
        read = await repository.find("device-1")
        assert read is not None

        await repository.remove(read)

        assert await repository.find("device-1") is None


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_removing_a_browser_never_stored_is_no_error(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.remove(a_trusted_device())

        assert await repository.find("device-1") is None


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_every_browser_of_a_user_in_a_realm_is_forgotten_and_no_other(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device("laptop"))
        await repository.save(a_trusted_device("phone"))
        await repository.save(a_trusted_device("bob's", user_identifier="bob"))
        await repository.save(a_trusted_device("admin", realm="admin"))

        await repository.remove_all("default", "ada")

        assert list(await repository.list("default", "ada")) == []
        assert await repository.find("bob's") is not None
        assert await repository.find("admin") is not None


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_validator_is_changed_from_the_one_expected(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(token_hash="hash-1"))
        read = await repository.find("device-1")
        assert read is not None

        assert await repository.rotate(read, "hash-1", "hash-2", NOW) is True
        found = await repository.find("device-1")

        assert found is not None
        assert found.get_token_hash() == "hash-2"
        assert found.get_previous_token_hash() == "hash-1"
        assert found.get_last_used_at() == NOW
        assert found.get_expires_at() == LATER


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_validator_changed_since_it_was_read_is_left_alone(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(token_hash="hash-1"))
        read = await repository.find("device-1")
        assert read is not None

        assert await repository.rotate(read, "hash-0", "hash-2", NOW) is False
        found = await repository.find("device-1")

        assert found is not None
        assert found.get_token_hash() == "hash-1"
        assert found.get_previous_token_hash() is None


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_rotation_that_wins_is_recorded_on_the_browser_handed_in(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(token_hash="hash-1"))
        read = await repository.find("device-1")
        assert read is not None

        _ = await repository.rotate(read, "hash-1", "hash-2", NOW)

        assert read.get_token_hash() == "hash-2"
        assert read.get_previous_token_hash() == "hash-1"
        assert read.get_last_used_at() == NOW


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_browser_never_stored_is_not_rotated(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        assert await repository.rotate(a_trusted_device(), "hash-1", "hash-2", NOW) is False


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_of_two_requests_that_read_the_browser_only_one_changes_its_validator(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(token_hash="hash-1"))
        one = await repository.find("device-1")
        other = await repository.find("device-1")
        assert one is not None
        assert other is not None

        rotations = [
            await repository.rotate(one, "hash-1", "hash-2", NOW),
            await repository.rotate(other, "hash-1", "hash-3", NOW),
        ]
        found = await repository.find("device-1")

        assert rotations == [True, False]
        assert found is not None
        assert found.get_token_hash() == "hash-2"


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_of_requests_let_loose_together_exactly_one_changes_the_validator(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(token_hash="hash-1"))
        read = await repository.find("device-1")
        assert read is not None

        rotations = await asyncio.gather(
            *(
                repository.rotate(read, "hash-1", f"hash-{racer + 2}", NOW)
                for racer in range(_RACERS)
            ),
        )

        assert sorted(rotations) == [False] * (_RACERS - 1) + [True]


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_the_browsers_whose_trust_ended_are_swept_and_counted(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device("ended", expires_at=EARLIER))
        await repository.save(a_trusted_device("trusted", expires_at=LATER))

        cleared = await repository.clear_expired()

        assert cleared == 1
        assert await repository.find("ended") is None
        assert await repository.find("trusted") is not None


@pytest.mark.parametrize("open_trusted_devices", _TRUSTED_DEVICES)
async def test_a_trust_ending_this_very_instant_is_kept(
    tmp_path: Path, open_trusted_devices: OpenTrustedDevices
) -> None:
    async with open_trusted_devices(tmp_path) as repository:
        await repository.save(a_trusted_device(expires_at=NOW))

        assert await repository.clear_expired() == 0
        assert await repository.find("device-1") is not None

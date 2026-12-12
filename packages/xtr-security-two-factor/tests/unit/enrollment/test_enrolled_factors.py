"""What a user enrolled, read through the repositories of the factors a deployment keeps."""

from __future__ import annotations

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.models import EARLIER, a_backup_code, a_totp_credential, an_email_credential
from xtr_security_two_factor.enrollment._enrolled_factors import EnrolledFactors
from xtr_security_two_factor.repository.in_memory.backup_code_repository import (
    BackupCodeRepository,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)

pytestmark = pytest.mark.anyio


def _factors(
    announcements: Announcements | None = None,
) -> tuple[
    EnrolledFactors,
    TotpCredentialRepository,
    EmailCredentialRepository,
    BackupCodeRepository,
]:
    apps, addresses, codes = (
        TotpCredentialRepository(),
        EmailCredentialRepository(),
        BackupCodeRepository(),
    )
    factors = EnrolledFactors(
        (announcements or Announcements()).dispatcher,
        totp_credential_repository=apps,
        email_credential_repository=addresses,
        backup_code_repository=codes,
    )
    return factors, apps, addresses, codes


async def test_the_status_tells_each_factor_held_and_begun() -> None:
    factors, apps, addresses, codes = _factors()
    await apps.save(a_totp_credential())
    await addresses.save(an_email_credential(confirmed_at=EARLIER))
    await addresses.save(an_email_credential("email-2", recipient="bob@example.org"))
    await codes.replace_all("default", "ada", [a_backup_code(), a_backup_code("code-2")])

    status = await factors.status("default", "ada")

    assert (status.totp_confirmed, status.totp_pending) == (False, True)
    assert status.backup_codes_remaining == 2
    assert (status.email_recipient, status.email_pending_recipient) == (
        "a***@e***.com",
        "b***@e***.org",
    )


async def test_a_deployment_keeping_no_factor_tells_none_offered() -> None:
    status = await EnrolledFactors(EventDispatcher()).status("default", "ada")

    assert (status.totp_offered, status.backup_codes_offered, status.email_offered) == (
        False,
        False,
        False,
    )


@pytest.mark.parametrize("held", ["app", "address"])
async def test_a_confirmed_factor_is_held(held: str) -> None:
    factors, apps, addresses, _ = _factors()
    if held == "app":
        await apps.save(a_totp_credential(confirmed_at=EARLIER))
    else:
        await addresses.save(an_email_credential(confirmed_at=EARLIER))

    assert await factors.holds_a_factor("default", "ada") is True


async def test_a_factor_begun_is_none_held() -> None:
    factors, apps, _, _ = _factors()
    await apps.save(a_totp_credential())

    assert await factors.holds_a_factor("default", "ada") is False


async def test_the_confirmed_address_is_read_whole() -> None:
    factors, _, addresses, _ = _factors()
    await addresses.save(an_email_credential(confirmed_at=EARLIER))

    assert await factors.confirmed_recipient("default", "ada") == "ada@example.com"
    assert await EnrolledFactors(EventDispatcher()).confirmed_recipient("default", "ada") is None


async def test_the_backup_codes_go_once_no_factor_is_left() -> None:
    factors, _, _, codes = _factors()
    await codes.replace_all("default", "ada", [a_backup_code()])

    dropped = await factors.drop_backup_codes_unless_a_factor_is_left("default", "ada")

    assert dropped is True
    assert not await codes.find_unused("default", "ada")


async def test_the_backup_codes_stay_beside_a_factor_left() -> None:
    factors, apps, _, codes = _factors()
    await apps.save(a_totp_credential(confirmed_at=EARLIER))
    await codes.replace_all("default", "ada", [a_backup_code()])

    dropped = await factors.drop_backup_codes_unless_a_factor_is_left("default", "ada")

    assert dropped is False
    assert len(await codes.find_unused("default", "ada")) == 1


async def test_the_backup_codes_dropped_are_announced_removed() -> None:
    announcements = Announcements(FactorChangedEvent)
    factors, _, _, codes = _factors(announcements)
    await codes.replace_all("staff", "ada", [a_backup_code(realm="staff")])

    _ = await factors.drop_backup_codes_unless_a_factor_is_left("staff", "ada")

    assert announcements.factor_changes() == [("ada", "staff", "backup_codes", "removed", None)]


async def test_the_backup_codes_kept_beside_a_factor_announce_nothing() -> None:
    announcements = Announcements(FactorChangedEvent)
    factors, apps, _, codes = _factors(announcements)
    await apps.save(a_totp_credential(confirmed_at=EARLIER))
    await codes.replace_all("default", "ada", [a_backup_code()])

    _ = await factors.drop_backup_codes_unless_a_factor_is_left("default", "ada")

    assert announcements.events == []


async def test_with_no_backup_code_held_nothing_dropped_is_announced() -> None:
    announcements = Announcements(FactorChangedEvent)
    factors, _, _, _ = _factors(announcements)

    _ = await factors.drop_backup_codes_unless_a_factor_is_left("default", "ada")

    assert announcements.events == []


def test_its_reading_names_only_the_type() -> None:
    assert repr(EnrolledFactors(EventDispatcher())) == "EnrolledFactors()"

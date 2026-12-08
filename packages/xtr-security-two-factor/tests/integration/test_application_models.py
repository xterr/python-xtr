"""The stored repositories over the application's own classes, mapped on its own base.

An application needing columns of its own names its class in a model's
``classname``, mixes the model's mapping mixin into it and maps it itself. The
driver then leaves the shipped table out, and the stored repository reads and
writes the application's class — its own columns included — through the same
compare-and-set statements as the shipped one's.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

import pytest
from xtr_clock import MockClock

from tests.support.app_models import (
    AppBackupCode,
    AppBase,
    AppEmailAuthCode,
    AppEmailCredential,
    AppTotpCredential,
    AppTrustedDevice,
)
from tests.support.models import (
    NOW,
    a_backup_code,
    a_totp_credential,
    a_trusted_device,
    an_email_auth_code,
    an_email_credential,
)
from tests.support.orm import CONNECTION, orm_driver, stored
from xtr_security_two_factor.repository import orm

if TYPE_CHECKING:
    from contextlib import AbstractAsyncContextManager
    from pathlib import Path

    from tests.support.orm import Database

pytestmark = pytest.mark.anyio


def _application_classes(tmp_path: Path) -> AbstractAsyncContextManager[Database]:
    """Return the database of a deployment configuring every class as the application's."""
    return stored(
        tmp_path,
        orm_driver(
            totp_credential_class=AppTotpCredential,
            backup_code_class=AppBackupCode,
            trusted_device_class=AppTrustedDevice,
            email_credential_class=AppEmailCredential,
            email_auth_code_class=AppEmailAuthCode,
        ),
        AppBase.metadata,
    )


async def _totp_credentials(database: Database) -> orm.TotpCredentialRepository:
    scope_factory, connection_registry = await database.units()
    return orm.TotpCredentialRepository(
        scope_factory,
        connection_registry,
        CONNECTION,
        AppTotpCredential,
    )


async def _backup_codes(database: Database) -> orm.BackupCodeRepository:
    scope_factory, connection_registry = await database.units()
    return orm.BackupCodeRepository(scope_factory, connection_registry, CONNECTION, AppBackupCode)


async def _trusted_devices(database: Database) -> orm.TrustedDeviceRepository:
    scope_factory, connection_registry = await database.units()
    return orm.TrustedDeviceRepository(
        scope_factory,
        connection_registry,
        CONNECTION,
        AppTrustedDevice,
        MockClock(NOW),
    )


async def _email_credentials(database: Database) -> orm.EmailCredentialRepository:
    scope_factory, connection_registry = await database.units()
    return orm.EmailCredentialRepository(
        scope_factory,
        connection_registry,
        CONNECTION,
        AppEmailCredential,
    )


async def _email_auth_codes(database: Database) -> orm.EmailAuthCodeRepository:
    scope_factory, connection_registry = await database.units()
    return orm.EmailAuthCodeRepository(
        scope_factory,
        connection_registry,
        CONNECTION,
        AppEmailAuthCode,
    )


async def test_the_driver_leaves_every_shipped_table_out(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        assert not any(name.startswith("two_factor_") for name in database.metadata.tables)
        assert {
            "app_totp_credential",
            "app_backup_code",
            "app_trusted_device",
            "app_email_credential",
            "app_email_auth_code",
        } <= set(database.metadata.tables)


async def test_an_enrolment_of_the_applications_class_keeps_its_own_column(
    tmp_path: Path,
) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _totp_credentials(database)
        credential = cast(
            "AppTotpCredential",
            a_totp_credential(credential_class=AppTotpCredential, confirmed_at=NOW),
        )
        credential.device_name = "Ada's phone"

        await repository.save(credential)
        found = await repository.find("default", "ada")

        assert isinstance(found, AppTotpCredential)
        assert found.device_name == "Ada's phone"
        assert found.get_secret() == "encrypted-secret"


async def test_a_time_step_of_the_applications_enrolment_is_claimed_once(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _totp_credentials(database)
        await repository.save(
            a_totp_credential(credential_class=AppTotpCredential, confirmed_at=NOW)
        )
        read = await repository.find("default", "ada")
        assert read is not None

        assert await repository.claim_time_step(read, 100, NOW) is True
        assert await repository.claim_time_step(read, 100, NOW) is False


async def test_a_second_enrolment_replaces_the_first_on_the_applications_table(
    tmp_path: Path,
) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _totp_credentials(database)
        await repository.save(
            a_totp_credential("first", credential_class=AppTotpCredential, confirmed_at=NOW)
        )

        await repository.save(
            a_totp_credential("second", credential_class=AppTotpCredential, confirmed_at=NOW)
        )

        assert await database.count("app_totp_credential") == 1


async def test_a_backup_code_of_the_applications_class_keeps_its_own_column(
    tmp_path: Path,
) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _backup_codes(database)
        code = cast("AppBackupCode", a_backup_code(code_class=AppBackupCode))
        code.batch = "2026-12"

        await repository.replace_all("default", "ada", [code])
        found = await repository.find_unused("default", "ada")

        assert [type(one) for one in found] == [AppBackupCode]
        assert cast("AppBackupCode", found[0]).batch == "2026-12"


async def test_a_backup_code_of_the_applications_class_is_spent_once(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _backup_codes(database)
        await repository.replace_all("default", "ada", [a_backup_code(code_class=AppBackupCode)])
        code = (await repository.find_unused("default", "ada"))[0]

        assert await repository.spend(code, NOW) is True
        assert await repository.spend(code, NOW) is False


async def test_a_browser_of_the_applications_class_keeps_its_own_column(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _trusted_devices(database)
        device = cast("AppTrustedDevice", a_trusted_device(device_class=AppTrustedDevice))
        device.country = "RO"

        await repository.save(device)
        found = await repository.find("device-1")

        assert isinstance(found, AppTrustedDevice)
        assert found.country == "RO"


async def test_a_validator_of_the_applications_browser_is_changed_once(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _trusted_devices(database)
        await repository.save(a_trusted_device(device_class=AppTrustedDevice))
        read = await repository.find("device-1")
        assert read is not None

        assert await repository.rotate(read, "hash-1", "hash-2", NOW) is True
        assert await repository.rotate(read, "hash-1", "hash-3", NOW) is False


async def test_an_address_of_the_applications_class_keeps_its_own_column(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _email_credentials(database)
        credential = cast(
            "AppEmailCredential",
            an_email_credential(credential_class=AppEmailCredential, confirmed_at=NOW),
        )
        credential.display_name = "Ada Lovelace"

        await repository.save(credential)
        found = await repository.find("default", "ada")

        assert isinstance(found, AppEmailCredential)
        assert found.display_name == "Ada Lovelace"


async def test_an_address_of_the_applications_class_is_confirmed_once(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _email_credentials(database)
        await repository.save(an_email_credential(credential_class=AppEmailCredential))
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        assert await repository.confirm(pending, NOW) is True
        assert await repository.confirm(pending, NOW) is False


async def test_a_code_of_the_applications_class_keeps_its_own_column(tmp_path: Path) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _email_auth_codes(database)
        code = cast("AppEmailAuthCode", an_email_auth_code(code_class=AppEmailAuthCode))
        code.template = "sign-in"

        await repository.issue(code)
        found = await repository.find_active("default", "ada", "sign_in", NOW)

        assert isinstance(found, AppEmailAuthCode)
        assert found.template == "sign-in"


async def test_a_code_of_the_applications_class_is_counted_and_spent_once(
    tmp_path: Path,
) -> None:
    async with _application_classes(tmp_path) as database:
        repository = await _email_auth_codes(database)
        await repository.issue(an_email_auth_code(code_class=AppEmailAuthCode))
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None

        assert await repository.record_failure(code, 5, NOW) == 1
        assert await repository.spend(code, NOW) is True
        assert await repository.spend(code, NOW) is False

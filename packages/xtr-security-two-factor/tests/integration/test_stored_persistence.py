"""Keeping the users' second factors in a database, as the bundle wires it.

The fixture's application keeps them on the default connection, whose URL each
test points at a SQLite file of its own. The tables are loaded into that
connection's definitions while the container is compiled — the very tables a
revision would create — and the repositories read and write them in units of
their own.
"""

from __future__ import annotations

from contextlib import contextmanager
from typing import TYPE_CHECKING, Final

import pytest
from advanced_alchemy.base import metadata_registry
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncEngine
from sqlalchemy.orm import class_mapper
from sqlalchemy.orm.exc import UnmappedClassError
from xtr_dependency_injection import Kernel
from xtr_mailer.bundle import MailerBundle
from xtr_orm.bundle import OrmBundle

from tests.fixtures.stored_persistence.config import (
    APPLICATION_CLASS_ENV,
    BIND_KEY,
    URL_VARIABLE,
    WITHOUT_ORM_BUNDLE_ENV,
)
from tests.support.app_models import AppBase, AppTotpCredential
from tests.support.models import (
    NOW,
    a_backup_code,
    a_totp_credential,
    a_trusted_device,
    an_email_auth_code,
    an_email_credential,
)
from xtr_security_two_factor import (
    BackupCodeRepositoryInterface,
    CredentialsRevoker,
    CredentialsRevokerInterface,
    EmailAuthCodeRepositoryInterface,
    EmailCredentialRepositoryInterface,
    TotpCredentialRepositoryInterface,
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.model import (
    BackupCode,
    EmailAuthCode,
    EmailCredential,
    TotpCredential,
    TrustedDevice,
)
from xtr_security_two_factor.repository import orm

if TYPE_CHECKING:
    from collections.abc import Generator
    from pathlib import Path

    from xtr_dependency_injection.kernel.booted_kernel import BootedKernel

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.stored_persistence"

#: Every model a driver of this package maps.
_SHIPPED: Final = (TotpCredential, BackupCode, TrustedDevice, EmailCredential, EmailAuthCode)


def _kernel(tmp_path: Path, env: str = "test") -> Kernel:
    """Return a kernel of the fixture's application, on a SQLite file under ``tmp_path``."""
    return Kernel(
        _FIXTURE,
        env=env,
        debug=True,
        bundles={
            TwoFactorBundle: {"all": True},
            OrmBundle: {"all": True},
            MailerBundle: {"all": True},
        },
        environ={URL_VARIABLE: f"sqlite+aiosqlite:///{tmp_path / 'two_factor.sqlite'}"},
    )


@contextmanager
def _unmapped() -> Generator[None]:
    """Take back, on the way out, whatever mapping a built container installed.

    The mapping lives on the shipped model classes, which the whole process
    shares, and a deployment maps once and keeps it; a test run builds many,
    so the driver's registry is let go of here, the way the driver's own
    reset does it. The application's own classes are mapped in their own
    registry, and are left alone.
    """
    try:
        yield
    finally:
        for model in _SHIPPED:
            try:
                mapper = class_mapper(model)
            except UnmappedClassError:
                continue
            mapper.registry.dispose()


async def _with_tables(booted: BootedKernel) -> None:
    """Create the tables the connection's definitions hold, and the application's own."""
    engine = await booted.container.get(AsyncEngine)
    async with engine.begin() as connection:
        await connection.run_sync(metadata_registry.get(BIND_KEY).create_all)
        await connection.run_sync(AppBase.metadata.create_all)


@pytest.mark.parametrize(
    ("store", "stored"),
    [
        (TotpCredentialRepositoryInterface, orm.TotpCredentialRepository),
        (BackupCodeRepositoryInterface, orm.BackupCodeRepository),
        (TrustedDeviceRepositoryInterface, orm.TrustedDeviceRepository),
        (EmailCredentialRepositoryInterface, orm.EmailCredentialRepository),
        (EmailAuthCodeRepositoryInterface, orm.EmailAuthCodeRepository),
        (CredentialsRevokerInterface, CredentialsRevoker),
    ],
)
async def test_every_store_is_the_stored_one(
    tmp_path: Path,
    store: type[object],
    stored: type[object],
) -> None:
    with _unmapped():
        async with await _kernel(tmp_path).boot() as booted:
            assert type(await booted.container.get(store)) is stored


async def test_the_tables_join_the_connections_definitions(tmp_path: Path) -> None:
    with _unmapped():
        async with await _kernel(tmp_path).boot():
            tables = set(metadata_registry.get(BIND_KEY).tables)

    assert {
        "two_factor_totp_credential",
        "two_factor_backup_code",
        "two_factor_trusted_device",
        "two_factor_email_credential",
        "two_factor_email_auth_code",
    } <= tables


async def test_a_store_reads_back_what_it_wrote_through_the_connection(tmp_path: Path) -> None:
    with _unmapped():
        async with await _kernel(tmp_path).boot() as booted:
            await _with_tables(booted)
            repository = await booted.container.get(TotpCredentialRepositoryInterface)

            await repository.save(a_totp_credential(confirmed_at=NOW))
            found = await repository.find("default", "ada")

    assert found is not None
    assert found.get_identifier() == "totp-1"


async def test_the_revoker_forgets_through_the_stored_repositories(tmp_path: Path) -> None:
    with _unmapped():
        async with await _kernel(tmp_path).boot() as booted:
            await _with_tables(booted)
            container = booted.container
            totp_credentials = await container.get(TotpCredentialRepositoryInterface)
            backup_codes = await container.get(BackupCodeRepositoryInterface)
            trusted_devices = await container.get(TrustedDeviceRepositoryInterface)
            email_credentials = await container.get(EmailCredentialRepositoryInterface)
            email_auth_codes = await container.get(EmailAuthCodeRepositoryInterface)
            await totp_credentials.save(a_totp_credential(confirmed_at=NOW))
            await backup_codes.replace_all("default", "ada", [a_backup_code()])
            await trusted_devices.save(a_trusted_device())
            await email_credentials.save(an_email_credential(confirmed_at=NOW))
            await email_auth_codes.issue(an_email_auth_code())

            revoker = await container.get(CredentialsRevokerInterface)
            await revoker.revoke_credentials_for_user("default", "ada")

            assert await totp_credentials.find("default", "ada") is None
            assert list(await backup_codes.find_unused("default", "ada")) == []
            assert list(await trusted_devices.list("default", "ada")) == []
            assert await email_credentials.find("default", "ada") is None
            assert await email_auth_codes.find_last("default", "ada", "sign_in") is None


async def test_the_applications_own_class_is_kept_and_the_shipped_table_left_out(
    tmp_path: Path,
) -> None:
    with _unmapped():
        async with await _kernel(tmp_path, APPLICATION_CLASS_ENV).boot() as booted:
            await _with_tables(booted)
            tables = set(metadata_registry.get(BIND_KEY).tables)
            repository = await booted.container.get(TotpCredentialRepositoryInterface)
            await repository.save(
                a_totp_credential(credential_class=AppTotpCredential, confirmed_at=NOW)
            )
            found = await repository.find("default", "ada")
            engine = await booted.container.get(AsyncEngine)
            async with engine.connect() as connection:
                counted = await connection.execute(
                    select(func.count()).select_from(AppTotpCredential.__table__),
                )

    assert "mfa_totp_credential" not in tables
    assert {"mfa_backup_code", "mfa_trusted_device"} <= tables
    assert isinstance(found, AppTotpCredential)
    assert counted.scalar_one() == 1


def test_without_the_orm_bundle_a_database_is_refused_naming_the_bundle_and_the_extra(
    tmp_path: Path,
) -> None:
    kernel = Kernel(
        _FIXTURE,
        env=WITHOUT_ORM_BUNDLE_ENV,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}},
        environ={URL_VARIABLE: f"sqlite+aiosqlite:///{tmp_path / 'two_factor.sqlite'}"},
    )

    with pytest.raises(InvalidConfigurationError) as refused:
        _ = kernel.build()

    message = str(refused.value)
    assert "orm bundle is not active" in message
    assert "OrmBundle" in message
    assert "xtr-security-two-factor[orm]" in message

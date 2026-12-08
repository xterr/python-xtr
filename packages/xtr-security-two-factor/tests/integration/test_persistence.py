"""Where the users' second factors live, as the bundle wires each persistence.

The fixture's default environment names no persistence; each other one names
one, and registers the application's own stores where it names them.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, Final

import pytest
from xtr_clock import Clock, MockClock
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.exception import ServiceNotFoundError, ServiceResolutionError
from xtr_dependency_injection.testing import boot_for_test
from xtr_mailer.bundle import MailerBundle

from tests.fixtures.persistence.config import (
    CUSTOM_ENV,
    IN_MEMORY_ENV,
    NOWHERE_ENV,
    PARTLY_CUSTOM_ENV,
    TRUSTING_PARTLY_CUSTOM_ENV,
    UNREGISTERED_ENV,
)
from tests.fixtures.persistence.services import (
    RegisteredBackupCodeStore,
    RegisteredCredentialsRevoker,
    RegisteredEmailAuthCodeStore,
    RegisteredEmailCredentialStore,
    RegisteredTotpCredentialStore,
    RegisteredTrustedDeviceStore,
)
from tests.support.models import (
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
from xtr_security_two_factor.repository import in_memory

if TYPE_CHECKING:
    from xtr_service_contracts import ContainerInterface

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.persistence"

#: Every store a persistence supplies.
_STORES: Final[tuple[type[object], ...]] = (
    TotpCredentialRepositoryInterface,
    BackupCodeRepositoryInterface,
    TrustedDeviceRepositoryInterface,
    EmailCredentialRepositoryInterface,
    EmailAuthCodeRepositoryInterface,
    CredentialsRevokerInterface,
)


def _kernel(env: str = "test") -> Kernel:
    """Return a kernel of the fixture's application, built in ``env``, with the mailer listed."""
    return Kernel(
        _FIXTURE,
        env=env,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}, MailerBundle: {"all": True}},
    )


async def _refused(
    container: ContainerInterface,
    service: type[object],
) -> InvalidConfigurationError:
    """Return the configuration refusal asking ``container`` for ``service`` reports.

    The container wraps whatever a factory raised, so what a deployment reads
    is the refusal's own message inside the container's report; this unwraps
    it and checks it really is the package's.
    """
    with pytest.raises(ServiceResolutionError) as reported:
        _ = await container.get(service)
    cause = reported.value.__cause__
    assert isinstance(cause, InvalidConfigurationError)

    return cause


@pytest.mark.parametrize("store", _STORES)
async def test_with_no_persistence_asking_for_a_store_names_the_setting(
    store: type[object],
) -> None:
    async with await _kernel(NOWHERE_ENV).boot() as booted:
        refusal = await _refused(booted.container, store)

    assert '"persistence" is not configured' in str(refusal)
    assert "config/packages/two_factor.py" in str(refusal)


async def test_a_factor_switched_off_has_no_store_at_all() -> None:
    async with await _kernel().boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(TotpCredentialRepositoryInterface)


@pytest.mark.parametrize(
    ("store", "held"),
    [
        (TotpCredentialRepositoryInterface, in_memory.TotpCredentialRepository),
        (BackupCodeRepositoryInterface, in_memory.BackupCodeRepository),
        (TrustedDeviceRepositoryInterface, in_memory.TrustedDeviceRepository),
        (EmailCredentialRepositoryInterface, in_memory.EmailCredentialRepository),
        (EmailAuthCodeRepositoryInterface, in_memory.EmailAuthCodeRepository),
        (CredentialsRevokerInterface, CredentialsRevoker),
    ],
)
async def test_in_this_process_every_store_is_the_in_process_one(
    store: type[object],
    held: type[object],
) -> None:
    async with await _kernel(IN_MEMORY_ENV).boot() as booted:
        assert type(await booted.container.get(store)) is held


async def test_in_this_process_the_revoker_forgets_through_every_store() -> None:
    async with await _kernel(IN_MEMORY_ENV).boot() as booted:
        totp_credentials = await booted.container.get(TotpCredentialRepositoryInterface)
        backup_codes = await booted.container.get(BackupCodeRepositoryInterface)
        trusted_devices = await booted.container.get(TrustedDeviceRepositoryInterface)
        email_credentials = await booted.container.get(EmailCredentialRepositoryInterface)
        email_auth_codes = await booted.container.get(EmailAuthCodeRepositoryInterface)
        await totp_credentials.save(a_totp_credential())
        await backup_codes.replace_all("default", "ada", [a_backup_code()])
        await trusted_devices.save(a_trusted_device())
        await email_credentials.save(an_email_credential())
        await email_auth_codes.issue(an_email_auth_code())

        revoker = await booted.container.get(CredentialsRevokerInterface)
        await revoker.revoke_credentials_for_user("default", "ada")

        assert await totp_credentials.find("default", "ada") is None
        assert await backup_codes.find_unused("default", "ada") == ()
        assert await trusted_devices.list("default", "ada") == ()
        assert await email_credentials.find_pending("default", "ada") is None
        assert await email_auth_codes.find_last("default", "ada", "sign_in") is None


async def test_in_this_process_the_end_of_a_trust_is_read_off_the_applications_clock() -> None:
    # Far from the machine's own time either way, so only the frozen clock
    # can tell this trust has ended.
    frozen = MockClock(datetime(2040, 1, 1, tzinfo=UTC))
    kernel = _kernel(IN_MEMORY_ENV)
    async with await boot_for_test(
        kernel,
        env=IN_MEMORY_ENV,
        overrides={Clock: Clock(frozen)},
    ) as booted:
        trusted_devices = await booted.container.get(TrustedDeviceRepositoryInterface)
        await trusted_devices.save(a_trusted_device(expires_at=datetime(2039, 1, 1, tzinfo=UTC)))

        assert await trusted_devices.clear_expired() == 1


@pytest.mark.parametrize(
    ("store", "named"),
    [
        (TotpCredentialRepositoryInterface, RegisteredTotpCredentialStore),
        (BackupCodeRepositoryInterface, RegisteredBackupCodeStore),
        (TrustedDeviceRepositoryInterface, RegisteredTrustedDeviceStore),
        (EmailCredentialRepositoryInterface, RegisteredEmailCredentialStore),
        (EmailAuthCodeRepositoryInterface, RegisteredEmailAuthCodeStore),
        (CredentialsRevokerInterface, RegisteredCredentialsRevoker),
    ],
)
async def test_in_the_applications_stores_every_store_is_the_one_it_named(
    store: type[object],
    named: type[object],
) -> None:
    async with await _kernel(CUSTOM_ENV).boot() as booted:
        assert type(await booted.container.get(store)) is named


async def test_a_factor_not_offered_has_no_store_in_the_applications_stores_either() -> None:
    async with await _kernel(PARTLY_CUSTOM_ENV).boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(TrustedDeviceRepositoryInterface)


def test_trusted_browsers_switched_on_with_no_store_named_are_refused_naming_both() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        _ = _kernel(TRUSTING_PARTLY_CUSTOM_ENV).build()

    assert "persistence.trusted_device_repository (needed by trusted_device.enabled)" in str(
        refused.value,
    )


async def test_with_no_revoker_named_the_bundles_forgets_through_the_stores_named() -> None:
    async with await _kernel(PARTLY_CUSTOM_ENV).boot() as booted:
        totp_credentials = await booted.container.get(TotpCredentialRepositoryInterface)
        await totp_credentials.save(a_totp_credential())

        revoker = await booted.container.get(CredentialsRevokerInterface)
        await revoker.revoke_credentials_for_user("default", "ada")

        assert type(revoker) is CredentialsRevoker
        assert await totp_credentials.find("default", "ada") is None


def test_stores_named_that_nothing_registers_are_refused_naming_each() -> None:
    with pytest.raises(InvalidConfigurationError, match="does not hold") as refused:
        _ = _kernel(UNREGISTERED_ENV).build()

    message = str(refused.value)
    assert "persistence.totp_credential_repository = ApplicationTotpCredentialStore" in message
    assert "persistence.credentials_revoker = ApplicationCredentialsRevoker" in message

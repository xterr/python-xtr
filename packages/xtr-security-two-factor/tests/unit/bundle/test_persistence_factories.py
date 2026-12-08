"""Building the repositories that keep the users' second factors in a database."""

from __future__ import annotations

import inspect
from typing import TYPE_CHECKING, cast

from xtr_clock import ClockInterface, MockClock
from xtr_dependency_injection import ScopeFactoryInterface
from xtr_orm import ConnectionRegistry

from tests.support.app_models import (
    AppBackupCode,
    AppEmailAuthCode,
    AppEmailCredential,
    AppTotpCredential,
    AppTrustedDevice,
)
from tests.support.models import NOW
from xtr_security_two_factor.bundle._persistence_factories import (
    backup_code_repository_factory,
    email_auth_code_repository_factory,
    email_credential_repository_factory,
    totp_credential_repository_factory,
    trusted_device_repository_factory,
)
from xtr_security_two_factor.repository.orm.backup_code_repository import BackupCodeRepository
from xtr_security_two_factor.repository.orm.email_auth_code_repository import (
    EmailAuthCodeRepository,
)
from xtr_security_two_factor.repository.orm.email_credential_repository import (
    EmailCredentialRepository,
)
from xtr_security_two_factor.repository.orm.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.repository.orm.trusted_device_repository import (
    TrustedDeviceRepository,
)

if TYPE_CHECKING:
    from collections.abc import Callable
    from types import FunctionType


def _wanted(factory: Callable[..., object]) -> dict[str, object]:
    """Return what the container hands ``factory``, by parameter, as it reads it."""
    return {
        name: cast("object", parameter.annotation)
        for name, parameter in inspect.signature(factory, eval_str=True).parameters.items()
    }


class _Units:
    """Stands for the kernel's scope factory: the factories only pass it on."""


def test_each_repository_asks_for_the_units_of_work_and_the_connections() -> None:
    for factory in (
        totp_credential_repository_factory("default", AppTotpCredential),
        backup_code_repository_factory("default", AppBackupCode),
        email_credential_repository_factory("default", AppEmailCredential),
        email_auth_code_repository_factory("default", AppEmailAuthCode),
    ):
        assert _wanted(factory) == {
            "scope_factory": ScopeFactoryInterface,
            "connection_registry": ConnectionRegistry,
        }


def test_the_trusted_browsers_ask_for_the_applications_clock_too() -> None:
    factory = trusted_device_repository_factory("default", AppTrustedDevice)

    assert _wanted(factory) == {
        "scope_factory": ScopeFactoryInterface,
        "connection_registry": ConnectionRegistry,
        "clock": ClockInterface,
    }


def test_each_factory_is_named_after_what_it_builds() -> None:
    names = [
        cast("FunctionType", factory).__name__
        for factory in (
            totp_credential_repository_factory("default", AppTotpCredential),
            backup_code_repository_factory("default", AppBackupCode),
            trusted_device_repository_factory("default", AppTrustedDevice),
            email_credential_repository_factory("default", AppEmailCredential),
            email_auth_code_repository_factory("default", AppEmailAuthCode),
        )
    ]

    assert names == [
        "two_factor_orm_totp_credential_repository",
        "two_factor_orm_backup_code_repository",
        "two_factor_orm_trusted_device_repository",
        "two_factor_orm_email_credential_repository",
        "two_factor_orm_email_auth_code_repository",
    ]


def test_each_factory_builds_its_repository_on_the_connection_and_class_named() -> None:
    units = _Units()
    connections = ConnectionRegistry()

    totp_credentials = totp_credential_repository_factory("reports", AppTotpCredential)(
        units,
        connections,
    )
    backup_codes = backup_code_repository_factory("reports", AppBackupCode)(units, connections)
    trusted_devices = trusted_device_repository_factory("reports", AppTrustedDevice)(
        units,
        connections,
        MockClock(NOW),
    )
    email_credentials = email_credential_repository_factory("reports", AppEmailCredential)(
        units,
        connections,
    )
    email_auth_codes = email_auth_code_repository_factory("reports", AppEmailAuthCode)(
        units,
        connections,
    )

    assert isinstance(totp_credentials, TotpCredentialRepository)
    assert totp_credentials._units.connection == "reports"
    assert totp_credentials._credential_class is AppTotpCredential
    assert isinstance(backup_codes, BackupCodeRepository)
    assert backup_codes._code_class is AppBackupCode
    assert isinstance(trusted_devices, TrustedDeviceRepository)
    assert trusted_devices._device_class is AppTrustedDevice
    assert isinstance(email_credentials, EmailCredentialRepository)
    assert email_credentials._units.connection == "reports"
    assert email_credentials._credential_class is AppEmailCredential
    assert isinstance(email_auth_codes, EmailAuthCodeRepository)
    assert email_auth_codes._code_class is AppEmailAuthCode

"""The stores an application answers for itself, named under ``persistence``."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, cast

import pytest

from tests.support.custom_repositories import (
    ApplicationBackupCodeStore,
    ApplicationCredentialsRevoker,
    ApplicationEmailAuthCodeStore,
    ApplicationEmailCredentialStore,
    ApplicationTotpCredentialStore,
    ApplicationTrustedDeviceStore,
)
from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.bundle._application_stores import (
    refuse_unnamed_stores,
    register_custom,
    stores_of,
)
from xtr_security_two_factor.bundle._kept_factors import KeptFactors
from xtr_security_two_factor.bundle.persistence_configs import CustomPersistenceConfig
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.repository.backup_code_repository_interface import (
    BackupCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Callable

#: Every factor kept.
_EVERY_FACTOR = KeptFactors()


def test_every_store_is_listed_under_its_setting_and_interface() -> None:
    listed = [
        (named.setting, named.interface)
        for named in stores_of(CustomPersistenceConfig(), _EVERY_FACTOR)
    ]

    assert listed == [
        ("persistence.totp_credential_repository", TotpCredentialRepositoryInterface),
        ("persistence.backup_code_repository", BackupCodeRepositoryInterface),
        ("persistence.trusted_device_repository", TrustedDeviceRepositoryInterface),
        ("persistence.email_credential_repository", EmailCredentialRepositoryInterface),
        ("persistence.email_auth_code_repository", EmailAuthCodeRepositoryInterface),
        ("persistence.credentials_revoker", CredentialsRevokerInterface),
    ]


def test_each_store_says_whether_its_factor_is_kept() -> None:
    kept = KeptFactors(totp_credentials=False, email=False)

    assert [named.kept for named in stores_of(CustomPersistenceConfig(), kept)] == [
        False,
        True,
        True,
        False,
        False,
        True,
    ]


def test_every_store_named_is_what_its_interface_reaches() -> None:
    services = RecordingConfigurator()
    persistence = CustomPersistenceConfig(
        totp_credential_repository=ApplicationTotpCredentialStore,
        backup_code_repository=ApplicationBackupCodeStore,
        credentials_revoker=ApplicationCredentialsRevoker,
    )

    register_custom(persistence, services.as_configurator(), _EVERY_FACTOR)

    assert services.aliases == {
        (TotpCredentialRepositoryInterface, None): (ApplicationTotpCredentialStore, None),
        (BackupCodeRepositoryInterface, None): (ApplicationBackupCodeStore, None),
        (CredentialsRevokerInterface, None): (ApplicationCredentialsRevoker, None),
    }


def test_a_store_of_a_factor_not_kept_is_left_alone() -> None:
    services = RecordingConfigurator()
    persistence = CustomPersistenceConfig(totp_credential_repository=ApplicationTotpCredentialStore)

    register_custom(persistence, services.as_configurator(), KeptFactors(totp_credentials=False))

    assert (TotpCredentialRepositoryInterface, None) not in services.aliases
    assert TotpCredentialRepositoryInterface not in [
        definition.service_type for definition in services.definitions
    ]


def test_a_repository_left_unnamed_refuses_naming_its_setting() -> None:
    services = RecordingConfigurator()

    register_custom(CustomPersistenceConfig(), services.as_configurator(), _EVERY_FACTOR)
    refusing = services.registered(TrustedDeviceRepositoryInterface, None)

    with pytest.raises(
        InvalidConfigurationError,
        match=re.escape('"persistence.trusted_device_repository"'),
    ):
        _ = cast("Callable[[], object]", refusing.provider)()


def test_a_revoker_left_unnamed_is_left_to_the_bundle() -> None:
    services = RecordingConfigurator()

    register_custom(CustomPersistenceConfig(), services.as_configurator(), _EVERY_FACTOR)

    assert [definition.service_type for definition in services.definitions] == [
        TotpCredentialRepositoryInterface,
        BackupCodeRepositoryInterface,
        TrustedDeviceRepositoryInterface,
        EmailCredentialRepositoryInterface,
        EmailAuthCodeRepositoryInterface,
    ]


def test_an_authenticator_app_switched_on_with_no_store_is_refused_naming_both_settings() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        refuse_unnamed_stores(CustomPersistenceConfig(), _EVERY_FACTOR)

    assert "persistence.totp_credential_repository (needed by totp.enabled)" in str(refused.value)


def test_a_factor_switched_off_needs_no_store() -> None:
    kept = KeptFactors(
        totp_credentials=False,
        backup_codes=False,
        trusted_devices=False,
        email=False,
    )

    refuse_unnamed_stores(CustomPersistenceConfig(), kept)


def test_a_factor_switched_on_with_its_store_named_is_served() -> None:
    refuse_unnamed_stores(
        CustomPersistenceConfig(
            totp_credential_repository=ApplicationTotpCredentialStore,
            backup_code_repository=ApplicationBackupCodeStore,
            trusted_device_repository=ApplicationTrustedDeviceStore,
            email_credential_repository=ApplicationEmailCredentialStore,
            email_auth_code_repository=ApplicationEmailAuthCodeStore,
        ),
        _EVERY_FACTOR,
    )


def test_backup_codes_switched_on_with_no_store_are_refused_naming_both_settings() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        refuse_unnamed_stores(
            CustomPersistenceConfig(totp_credential_repository=ApplicationTotpCredentialStore),
            _EVERY_FACTOR,
        )

    assert "persistence.backup_code_repository (needed by backup_codes.enabled)" in str(
        refused.value,
    )


def test_trusted_browsers_switched_on_with_no_store_are_refused_naming_both_settings() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        refuse_unnamed_stores(
            CustomPersistenceConfig(
                totp_credential_repository=ApplicationTotpCredentialStore,
                backup_code_repository=ApplicationBackupCodeStore,
            ),
            _EVERY_FACTOR,
        )

    assert "persistence.trusted_device_repository (needed by trusted_device.enabled)" in str(
        refused.value,
    )


def test_codes_by_email_switched_on_with_no_store_are_refused_naming_both_settings() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        refuse_unnamed_stores(
            CustomPersistenceConfig(email_credential_repository=ApplicationEmailCredentialStore),
            KeptFactors(totp_credentials=False, backup_codes=False, trusted_devices=False),
        )

    assert "persistence.email_auth_code_repository (needed by email.enabled)" in str(
        refused.value,
    )
    assert "email_credential_repository" not in str(refused.value)

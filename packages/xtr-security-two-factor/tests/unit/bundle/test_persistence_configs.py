"""The places a deployment can keep its users' second factors."""

from __future__ import annotations

import re
from dataclasses import FrozenInstanceError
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
from xtr_security_two_factor.bundle.persistence_configs import (
    CustomPersistenceConfig,
    InMemoryPersistenceConfig,
    OrmPersistenceConfig,
)
from xtr_security_two_factor.exception import InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import Callable


def test_the_stored_persistence_defaults_to_the_default_connection() -> None:
    stored = OrmPersistenceConfig()

    assert stored.connection == "default"
    assert stored.table_prefix == "two_factor_"


def test_the_stored_persistence_is_told_apart_by_its_type() -> None:
    assert OrmPersistenceConfig().type == "orm"


def test_a_stored_persistence_naming_no_connection_is_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match=re.escape('"persistence.connection"')):
        _ = OrmPersistenceConfig(connection="")


def test_the_in_process_persistence_is_told_apart_by_its_type() -> None:
    assert InMemoryPersistenceConfig().type == "in_memory"


def test_the_in_process_persistence_takes_no_options() -> None:
    assert InMemoryPersistenceConfig() == InMemoryPersistenceConfig()


def test_the_applications_persistence_is_told_apart_by_its_type() -> None:
    assert CustomPersistenceConfig().type == "custom"


def test_the_applications_persistence_names_no_store_unless_told() -> None:
    named = CustomPersistenceConfig()

    assert named.totp_credential_repository is None
    assert named.backup_code_repository is None
    assert named.trusted_device_repository is None
    assert named.email_credential_repository is None
    assert named.email_auth_code_repository is None
    assert named.credentials_revoker is None


def test_the_applications_persistence_names_each_store_it_is_given() -> None:
    named = CustomPersistenceConfig(
        totp_credential_repository=ApplicationTotpCredentialStore,
        backup_code_repository=ApplicationBackupCodeStore,
        trusted_device_repository=ApplicationTrustedDeviceStore,
        email_credential_repository=ApplicationEmailCredentialStore,
        email_auth_code_repository=ApplicationEmailAuthCodeStore,
        credentials_revoker=ApplicationCredentialsRevoker,
    )

    assert named.totp_credential_repository is ApplicationTotpCredentialStore
    assert named.backup_code_repository is ApplicationBackupCodeStore
    assert named.trusted_device_repository is ApplicationTrustedDeviceStore
    assert named.email_credential_repository is ApplicationEmailCredentialStore
    assert named.email_auth_code_repository is ApplicationEmailAuthCodeStore
    assert named.credentials_revoker is ApplicationCredentialsRevoker


@pytest.mark.parametrize(
    "setting",
    [
        "totp_credential_repository",
        "backup_code_repository",
        "trusted_device_repository",
        "email_credential_repository",
        "email_auth_code_repository",
        "credentials_revoker",
    ],
)
def test_a_store_named_by_something_else_than_a_class_is_refused(setting: str) -> None:
    # Built as an application that is never type-checked would build it.
    build = cast("Callable[..., CustomPersistenceConfig]", CustomPersistenceConfig)

    with pytest.raises(InvalidConfigurationError, match=re.escape(f'"persistence.{setting}"')):
        _ = build(**{setting: "ApplicationStore"})


def test_it_is_frozen() -> None:
    config = CustomPersistenceConfig()

    with pytest.raises(FrozenInstanceError):
        config.credentials_revoker = ApplicationCredentialsRevoker  # pyright: ignore[reportAttributeAccessIssue] -- the refusal is the point  # ty: ignore[invalid-assignment] -- the refusal is the point

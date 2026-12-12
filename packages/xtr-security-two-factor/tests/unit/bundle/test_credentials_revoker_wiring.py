"""Registering the bundle's revoker over the stores a deployment keeps."""

from __future__ import annotations

import inspect
from typing import cast

from xtr_event_dispatcher import EventDispatcher
from xtr_event_dispatcher_contracts import EventDispatcherInterface

from tests.support.wiring import RecordingConfigurator
from xtr_security_two_factor.bundle._credentials_revoker_wiring import (
    credentials_revoker_factory,
    register_credentials_revoker,
)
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
from xtr_security_two_factor.service.credentials_revoker import CredentialsRevoker
from xtr_security_two_factor.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)


def test_the_revoker_registered_is_the_one_its_interface_reaches() -> None:
    services = RecordingConfigurator()

    register_credentials_revoker(
        services.as_configurator(),
        totp_credentials=True,
        backup_codes=False,
        trusted_devices=False,
        email=False,
    )

    factory = services.registered(CredentialsRevoker, None).provider
    assert services.aliases == {(CredentialsRevokerInterface, None): (CredentialsRevoker, None)}
    assert set(factory.__annotations__) == {
        "event_dispatcher",
        "totp_credential_repository",
        "return",
    }


def test_the_revoker_factory_names_every_repository_kept() -> None:
    factory = credentials_revoker_factory(
        totp_credentials=True,
        backup_codes=True,
        trusted_devices=True,
        email=True,
    )

    assert factory.__annotations__ == {
        "event_dispatcher": EventDispatcherInterface,
        "return": CredentialsRevoker,
        "totp_credential_repository": TotpCredentialRepositoryInterface,
        "backup_code_repository": BackupCodeRepositoryInterface,
        "trusted_device_repository": TrustedDeviceRepositoryInterface,
        "email_credential_repository": EmailCredentialRepositoryInterface,
        "email_auth_code_repository": EmailAuthCodeRepositoryInterface,
    }


def test_the_revoker_factory_leaves_a_repository_not_kept_at_its_default() -> None:
    factory = credentials_revoker_factory(
        totp_credentials=False,
        backup_codes=True,
        trusted_devices=False,
        email=False,
    )

    parameters = inspect.signature(factory).parameters

    assert "totp_credential_repository" not in factory.__annotations__
    assert cast("object", parameters["totp_credential_repository"].default) is None
    assert "email_auth_code_repository" not in factory.__annotations__
    assert cast("object", parameters["email_auth_code_repository"].default) is None


def test_the_revoker_factory_builds_the_bundles_revoker() -> None:
    factory = credentials_revoker_factory(
        totp_credentials=False,
        backup_codes=False,
        trusted_devices=False,
        email=False,
    )

    assert isinstance(cast("object", factory(EventDispatcher())), CredentialsRevoker)

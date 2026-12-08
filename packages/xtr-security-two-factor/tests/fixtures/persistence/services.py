"""The application's own stores, registered in the environments that name them."""

from __future__ import annotations

from typing import final

from xtr_dependency_injection import as_service

from tests.support.custom_repositories import (
    ApplicationBackupCodeStore,
    ApplicationCredentialsRevoker,
    ApplicationTotpCredentialStore,
    ApplicationTrustedDeviceStore,
)

__all__ = [
    "RegisteredBackupCodeStore",
    "RegisteredCredentialsRevoker",
    "RegisteredTotpCredentialStore",
    "RegisteredTrustedDeviceStore",
]


@final
@as_service
class RegisteredTotpCredentialStore(ApplicationTotpCredentialStore):
    """The application's enrolments, registered as a service."""


@final
@as_service
class RegisteredBackupCodeStore(ApplicationBackupCodeStore):
    """The application's backup codes, registered as a service."""


@final
@as_service
class RegisteredTrustedDeviceStore(ApplicationTrustedDeviceStore):
    """The application's trusted browsers, registered as a service."""


@final
@as_service
class RegisteredCredentialsRevoker(ApplicationCredentialsRevoker):
    """The application's revoker, registered as a service."""

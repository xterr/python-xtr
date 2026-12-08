"""The application's own stores, registered in the environments that name them.

Beside them, the storage the codes the fixture emails are counted in.
"""

from __future__ import annotations

from typing import final

from xtr_dependency_injection import as_service
from xtr_rate_limiter import InMemoryStorage, StorageInterface

from tests.support.custom_repositories import (
    ApplicationBackupCodeStore,
    ApplicationCredentialsRevoker,
    ApplicationEmailAuthCodeStore,
    ApplicationEmailCredentialStore,
    ApplicationTotpCredentialStore,
    ApplicationTrustedDeviceStore,
)

__all__ = [
    "RegisteredBackupCodeStore",
    "RegisteredCredentialsRevoker",
    "RegisteredEmailAuthCodeStore",
    "RegisteredEmailCredentialStore",
    "RegisteredTotpCredentialStore",
    "RegisteredTrustedDeviceStore",
    "fixture_rate_limiter_storage",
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
class RegisteredEmailCredentialStore(ApplicationEmailCredentialStore):
    """The application's email addresses, registered as a service."""


@final
@as_service
class RegisteredEmailAuthCodeStore(ApplicationEmailAuthCodeStore):
    """The application's emailed codes, registered as a service."""


@final
@as_service
class RegisteredCredentialsRevoker(ApplicationCredentialsRevoker):
    """The application's revoker, registered as a service."""


@as_service
def fixture_rate_limiter_storage() -> StorageInterface:
    """The storage the fixture's limits count in, in this process's memory."""
    return InMemoryStorage()

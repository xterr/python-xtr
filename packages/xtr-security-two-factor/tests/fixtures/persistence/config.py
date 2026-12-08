"""The persistence of each environment the fixture is built in."""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure, when

from tests.fixtures.persistence.services import (
    RegisteredBackupCodeStore,
    RegisteredCredentialsRevoker,
    RegisteredEmailAuthCodeStore,
    RegisteredEmailCredentialStore,
    RegisteredTotpCredentialStore,
    RegisteredTrustedDeviceStore,
)
from tests.support.custom_repositories import (
    ApplicationCredentialsRevoker,
    ApplicationTotpCredentialStore,
)
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    CustomPersistenceConfig,
    EmailConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TrustedDeviceConfig,
    TwoFactorConfig,
)

__all__ = [
    "CUSTOM_ENV",
    "IN_MEMORY_ENV",
    "NOWHERE_ENV",
    "PARTLY_CUSTOM_ENV",
    "TRUSTING_PARTLY_CUSTOM_ENV",
    "UNREGISTERED_ENV",
    "in_the_applications_own_stores",
    "in_this_process",
    "in_unregistered_stores",
    "nowhere",
    "partly_in_the_applications_own_stores",
    "trusting_browsers_with_no_store_named",
]

#: Every factor offered, and no persistence named.
NOWHERE_ENV: Final = "nowhere"

#: Everything in this process.
IN_MEMORY_ENV: Final = "in_memory"

#: Everything in the application's own stores, the revoker its own too.
CUSTOM_ENV: Final = "custom"

#: Only the enrolments in a store of the application's own; nothing else named.
PARTLY_CUSTOM_ENV: Final = "partly_custom"

#: Stores named that nothing registers.
UNREGISTERED_ENV: Final = "unregistered"

#: Trusted browsers switched on, and only the enrolments' store named.
TRUSTING_PARTLY_CUSTOM_ENV: Final = "trusting_partly_custom"

#: An authenticator app, switched on.
_TOTP: Final = TotpConfig(enabled=True)

#: Backup codes, switched on.
_BACKUP_CODES: Final = BackupCodesConfig(enabled=True)

#: Trusted browsers, switched on.
_TRUSTED_DEVICE: Final = TrustedDeviceConfig(enabled=True)

#: Codes sent by email, switched on.
_EMAIL: Final = EmailConfig(enabled=True)


@configure
@when(NOWHERE_ENV)
def nowhere() -> TwoFactorConfig:
    """Offer every factor, and name nowhere to keep them."""
    return TwoFactorConfig(
        totp=_TOTP,
        backup_codes=_BACKUP_CODES,
        trusted_device=_TRUSTED_DEVICE,
        email=_EMAIL,
    )


@configure
@when(IN_MEMORY_ENV)
def in_this_process() -> TwoFactorConfig:
    """Keep everything in this process."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        totp=_TOTP,
        backup_codes=_BACKUP_CODES,
        trusted_device=_TRUSTED_DEVICE,
        email=_EMAIL,
    )


@configure
@when(CUSTOM_ENV)
def in_the_applications_own_stores() -> TwoFactorConfig:
    """Keep everything in the stores the application registers."""
    return TwoFactorConfig(
        persistence=CustomPersistenceConfig(
            totp_credential_repository=RegisteredTotpCredentialStore,
            backup_code_repository=RegisteredBackupCodeStore,
            trusted_device_repository=RegisteredTrustedDeviceStore,
            email_credential_repository=RegisteredEmailCredentialStore,
            email_auth_code_repository=RegisteredEmailAuthCodeStore,
            credentials_revoker=RegisteredCredentialsRevoker,
        ),
        totp=_TOTP,
        backup_codes=_BACKUP_CODES,
        trusted_device=_TRUSTED_DEVICE,
        email=_EMAIL,
    )


@configure
@when(PARTLY_CUSTOM_ENV)
def partly_in_the_applications_own_stores() -> TwoFactorConfig:
    """Keep only the enrolments, in a store the application registers; nothing else offered."""
    return TwoFactorConfig(
        persistence=CustomPersistenceConfig(
            totp_credential_repository=RegisteredTotpCredentialStore,
        ),
        totp=_TOTP,
    )


@configure
@when(TRUSTING_PARTLY_CUSTOM_ENV)
def trusting_browsers_with_no_store_named() -> TwoFactorConfig:
    """Let users trust a browser, and name a store for the enrolments alone."""
    return TwoFactorConfig(
        persistence=CustomPersistenceConfig(
            totp_credential_repository=RegisteredTotpCredentialStore,
        ),
        totp=_TOTP,
        trusted_device=_TRUSTED_DEVICE,
    )


@configure
@when(UNREGISTERED_ENV)
def in_unregistered_stores() -> TwoFactorConfig:
    """Name two stores nothing registers."""
    return TwoFactorConfig(
        persistence=CustomPersistenceConfig(
            totp_credential_repository=ApplicationTotpCredentialStore,
            credentials_revoker=ApplicationCredentialsRevoker,
        ),
    )

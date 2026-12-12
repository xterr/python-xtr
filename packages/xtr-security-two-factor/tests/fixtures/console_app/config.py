"""What the console's deployment offers, per environment."""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure, when, when_not

from tests.fixtures.email_settings.services import OwnAuthCodeMailer
from tests.support.encryption import KEY
from tests.support.trusted_devices import SECRET
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    EmailConfig,
    InMemoryPersistenceConfig,
    TotpConfig,
    TrustedDeviceConfig,
    TwoFactorConfig,
)

__all__ = ["APP_ONLY_ENV", "every_factor", "the_app_alone"]

#: The environment offering an authenticator app alone.
APP_ONLY_ENV: Final = "app_only"


@configure
@when_not(APP_ONLY_ENV)
def every_factor() -> TwoFactorConfig:
    """Offer every factor, kept in this process, codes by email kept by the application."""
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        totp=TotpConfig(enabled=True),
        backup_codes=BackupCodesConfig(enabled=True, count=3),
        trusted_device=TrustedDeviceConfig(enabled=True, secret=SECRET),
        email=EmailConfig(enabled=True, mailer=OwnAuthCodeMailer),
        encryption_keys=(KEY,),
    )


@configure
@when(APP_ONLY_ENV)
def the_app_alone() -> TwoFactorConfig:
    """Offer an authenticator app alone, kept in this process."""
    return TwoFactorConfig(persistence=InMemoryPersistenceConfig(), totp=TotpConfig(enabled=True))

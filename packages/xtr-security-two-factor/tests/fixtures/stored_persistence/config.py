"""The persistence and the connection of each environment the fixture is built in."""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure, env, when, when_not
from xtr_orm.bundle import ConnectionConfig, OrmConfig

from tests.support.app_models import AppTotpCredential
from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    EmailConfig,
    OrmPersistenceConfig,
    TotpConfig,
    TotpCredentialConfig,
    TrustedDeviceConfig,
    TwoFactorConfig,
)

__all__ = [
    "APPLICATION_CLASS_ENV",
    "BIND_KEY",
    "URL_VARIABLE",
    "WITHOUT_ORM_BUNDLE_ENV",
    "in_a_database",
    "in_a_database_with_the_applications_enrolments",
    "orm",
]

BIND_KEY: Final = "xtr_security_two_factor_test_app"
"""Where this application's table definitions live; its own, so no other test's join them."""

URL_VARIABLE: Final = "TWO_FACTOR_ORM_URL"
"""Where the connection's URL is read from, so each test gets a file of its own."""

APPLICATION_CLASS_ENV: Final = "application_class"
"""The enrolments are the application's own class, under a prefix of their own."""

WITHOUT_ORM_BUNDLE_ENV: Final = "without_orm_bundle"
"""The kernel lists no orm bundle, so nothing configures a connection."""


@configure
@when_not(APPLICATION_CLASS_ENV)
def in_a_database() -> TwoFactorConfig:
    """Keep everything in the default connection's tables."""
    return TwoFactorConfig(
        persistence=OrmPersistenceConfig(),
        totp=TotpConfig(enabled=True),
        backup_codes=BackupCodesConfig(enabled=True),
        trusted_device=TrustedDeviceConfig(enabled=True),
        email=EmailConfig(enabled=True),
    )


@configure
@when(APPLICATION_CLASS_ENV)
def in_a_database_with_the_applications_enrolments() -> TwoFactorConfig:
    """Keep the enrolments as the application's own class, the rest under a prefix."""
    return TwoFactorConfig(
        persistence=OrmPersistenceConfig(table_prefix="mfa_"),
        totp_credential=TotpCredentialConfig(classname=AppTotpCredential),
        totp=TotpConfig(enabled=True),
        backup_codes=BackupCodesConfig(enabled=True),
        trusted_device=TrustedDeviceConfig(enabled=True),
    )


@configure
@when_not(WITHOUT_ORM_BUNDLE_ENV)
def orm() -> OrmConfig:
    """One connection, its definitions under a bind key of this application's own."""
    return OrmConfig(
        connections={"default": ConnectionConfig(url=env(URL_VARIABLE), bind_key=BIND_KEY)},
    )

"""The environments offering backup codes beside a provider recording its proof as ``sms``."""

from __future__ import annotations

from typing import Final

from xtr_dependency_injection import configure, when

from xtr_security_two_factor.bundle import (
    BackupCodesConfig,
    InMemoryPersistenceConfig,
    TwoFactorConfig,
)

__all__ = [
    "BACKUP_CODES_ENV",
    "BACKUP_CODES_LEAVING_OUT_OTP_ENV",
    "BACKUP_CODES_NAMING_OTP_ENV",
    "naming_methods_that_hold_otp",
    "naming_methods_that_leave_out_otp",
    "offering_backup_codes",
]

#: Backup codes are offered, the methods a second factor is proven by left out.
BACKUP_CODES_ENV: Final = "backup_codes"

#: Backup codes are offered, the methods named leaving out the one a backup code records.
BACKUP_CODES_LEAVING_OUT_OTP_ENV: Final = "backup_codes_leaving_out_otp"

#: Backup codes are offered, the methods named holding the one a backup code records.
BACKUP_CODES_NAMING_OTP_ENV: Final = "backup_codes_naming_otp"


def _offering_backup_codes(second_factor_methods: tuple[str, ...] | None) -> TwoFactorConfig:
    return TwoFactorConfig(
        persistence=InMemoryPersistenceConfig(),
        backup_codes=BackupCodesConfig(enabled=True),
        second_factor_methods=second_factor_methods,
    )


@configure
@when(BACKUP_CODES_ENV)
def offering_backup_codes() -> TwoFactorConfig:
    """Offer backup codes, naming no method a second factor is proven by."""
    return _offering_backup_codes(None)


@configure
@when(BACKUP_CODES_LEAVING_OUT_OTP_ENV)
def naming_methods_that_leave_out_otp() -> TwoFactorConfig:
    """Offer backup codes, naming only the provider's method."""
    return _offering_backup_codes(("sms",))


@configure
@when(BACKUP_CODES_NAMING_OTP_ENV)
def naming_methods_that_hold_otp() -> TwoFactorConfig:
    """Offer backup codes, naming the provider's method and the one a backup code records."""
    return _offering_backup_codes(("otp", "sms"))

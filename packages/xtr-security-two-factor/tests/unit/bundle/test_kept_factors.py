"""Which of the users' second factors a deployment keeps, read off its configuration."""

from __future__ import annotations

from xtr_security_two_factor.bundle._kept_factors import KeptFactors
from xtr_security_two_factor.bundle.backup_codes_config import BackupCodesConfig
from xtr_security_two_factor.bundle.email_config import EmailConfig
from xtr_security_two_factor.bundle.totp_config import TotpConfig
from xtr_security_two_factor.bundle.trusted_device_config import TrustedDeviceConfig
from xtr_security_two_factor.bundle.two_factor_config import TwoFactorConfig


def test_every_factor_is_kept_unless_told_otherwise() -> None:
    assert KeptFactors() == KeptFactors(
        totp_credentials=True,
        backup_codes=True,
        trusted_devices=True,
        email=True,
    )


def test_an_authenticator_app_switched_off_keeps_no_enrolment() -> None:
    assert not KeptFactors.of(TwoFactorConfig()).totp_credentials


def test_an_authenticator_app_switched_on_keeps_the_enrolments() -> None:
    assert KeptFactors.of(TwoFactorConfig(totp=TotpConfig(enabled=True))).totp_credentials


def test_backup_codes_switched_off_are_not_kept() -> None:
    assert not KeptFactors.of(TwoFactorConfig()).backup_codes


def test_backup_codes_switched_on_are_kept() -> None:
    config = TwoFactorConfig(backup_codes=BackupCodesConfig(enabled=True))

    assert KeptFactors.of(config).backup_codes


def test_trusted_browsers_switched_off_are_not_kept() -> None:
    assert not KeptFactors.of(TwoFactorConfig()).trusted_devices


def test_trusted_browsers_switched_on_are_kept() -> None:
    config = TwoFactorConfig(trusted_device=TrustedDeviceConfig(enabled=True))

    assert KeptFactors.of(config).trusted_devices


def test_codes_by_email_switched_off_keep_no_address_and_no_code() -> None:
    assert not KeptFactors.of(TwoFactorConfig()).email


def test_codes_by_email_switched_on_keep_the_addresses_and_the_codes() -> None:
    assert KeptFactors.of(TwoFactorConfig(email=EmailConfig(enabled=True))).email

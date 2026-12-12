"""What the command package exports."""

from __future__ import annotations

from xtr_security_two_factor import command


def test_the_package_exports_every_command() -> None:
    assert command.__all__ == [
        "ClearExpiredCommand",
        "ForgetTrustedDevicesCommand",
        "GenerateBackupCodesCommand",
        "ListTrustedDevicesCommand",
        "TwoFactorDevCodeCommand",
        "TwoFactorDisableCommand",
        "TwoFactorStatusCommand",
    ]

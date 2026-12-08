"""What the trusted-browser package exports."""

from __future__ import annotations

from xtr_security_two_factor import trusted_device


def test_the_package_exports_its_public_classes() -> None:
    assert trusted_device.__all__ == [
        "FactorGeneration",
        "TrustedDeviceCookie",
        "TrustedDeviceCookieListener",
        "TrustedDeviceManager",
        "TrustedDeviceManagerInterface",
    ]

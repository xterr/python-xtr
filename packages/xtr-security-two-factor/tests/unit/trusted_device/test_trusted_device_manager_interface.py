"""What trusts a browser to skip the second step, tells a trusted one, and forgets them."""

from __future__ import annotations

from tests.support.trusted_devices import TrustedDevices
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)


def test_the_shipped_manager_answers_to_the_contract() -> None:
    assert isinstance(TrustedDevices().manager, TrustedDeviceManagerInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), TrustedDeviceManagerInterface)

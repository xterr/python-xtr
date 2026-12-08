"""What a stored trusted browser answers to."""

from __future__ import annotations

from tests.support.models import a_trusted_device
from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface


def test_the_shipped_trusted_browser_answers_to_it() -> None:
    assert isinstance(a_trusted_device(), TrustedDeviceInterface)


def test_an_object_holding_nothing_does_not() -> None:
    assert not isinstance(object(), TrustedDeviceInterface)

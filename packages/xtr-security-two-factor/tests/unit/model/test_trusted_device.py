"""The stored trusted browser a deployment gets when it asks for no columns of its own."""

from __future__ import annotations

from xtr_security_two_factor.model.abstract_trusted_device import AbstractTrustedDevice
from xtr_security_two_factor.model.trusted_device import TrustedDevice


def test_it_is_the_abstract_trusted_browser() -> None:
    assert issubclass(TrustedDevice, AbstractTrustedDevice)


def test_it_adds_nothing_to_it() -> None:
    added = {name for name in vars(TrustedDevice) if not name.startswith("_")}

    assert added == set()

"""What supplies the addresses a sign-in may skip its second step from."""

from __future__ import annotations

from xtr_security_two_factor.ip_whitelist.default_ip_whitelist_provider import (
    DefaultIpWhitelistProvider,
)
from xtr_security_two_factor.ip_whitelist.ip_whitelist_provider_interface import (
    IpWhitelistProviderInterface,
)


def test_the_shipped_provider_answers_to_it() -> None:
    assert isinstance(DefaultIpWhitelistProvider([]), IpWhitelistProviderInterface)


def test_an_object_that_lists_nothing_does_not() -> None:
    assert not isinstance(object(), IpWhitelistProviderInterface)

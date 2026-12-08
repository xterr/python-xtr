"""One allow list, the same for every sign-in: the one the configuration names."""

from __future__ import annotations

import pytest

from tests.support.sign_in import a_context, a_first_factor_token, a_user
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.ip_whitelist.default_ip_whitelist_provider import (
    DefaultIpWhitelistProvider,
)

pytestmark = pytest.mark.anyio


async def test_it_supplies_the_list_it_was_configured_with() -> None:
    provider = DefaultIpWhitelistProvider(["10.0.0.0/8", "203.0.113.7"])

    assert await provider.get_whitelisted_ips(a_context()) == ("10.0.0.0/8", "203.0.113.7")


async def test_it_supplies_the_same_list_whoever_signs_in() -> None:
    provider = DefaultIpWhitelistProvider(["10.0.0.0/8"])

    assert await provider.get_whitelisted_ips(
        a_context(a_first_factor_token(a_user("bob"))),
    ) == ("10.0.0.0/8",)


async def test_a_list_changed_after_configuration_changes_nothing() -> None:
    ips = ["10.0.0.0/8"]
    provider = DefaultIpWhitelistProvider(ips)

    ips.append("0.0.0.0/0")

    assert await provider.get_whitelisted_ips(a_context()) == ("10.0.0.0/8",)


@pytest.mark.parametrize("entry", ["10.0.0.0/33", "10.0.0.1, 10.0.0.2", ""])
def test_an_entry_naming_no_network_is_refused_as_it_is_built(entry: str) -> None:
    with pytest.raises(InvalidConfigurationError, match="ip_whitelist"):
        _ = DefaultIpWhitelistProvider(["10.0.0.0/8", entry])

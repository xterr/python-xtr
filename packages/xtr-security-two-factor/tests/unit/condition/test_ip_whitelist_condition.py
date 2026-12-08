"""Skipping the second step for a sign-in from an address the application trusts."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_http_message import ServerRequest

from tests.support.sign_in import a_context, a_request
from xtr_security_two_factor.authentication_context_interface import (
    AuthenticationContextInterface,
)
from xtr_security_two_factor.condition.ip_whitelist_condition import IpWhitelistCondition
from xtr_security_two_factor.ip_whitelist.default_ip_whitelist_provider import (
    DefaultIpWhitelistProvider,
)
from xtr_security_two_factor.ip_whitelist.ip_whitelist_provider_interface import (
    IpWhitelistProviderInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

pytestmark = pytest.mark.anyio


@final
class _Provider(IpWhitelistProviderInterface):
    """Supplies one list, and records the sign-ins it was asked about."""

    def __init__(self, ips: Sequence[str]) -> None:
        self._ips = tuple(ips)
        self.asked: list[AuthenticationContextInterface] = []

    @override
    async def get_whitelisted_ips(self, context: AuthenticationContextInterface) -> Sequence[str]:
        self.asked.append(context)
        return self._ips


async def _goes_through(address: str | None, ips: Sequence[str]) -> bool:
    context = a_context(request=a_request("/login", address))
    condition = IpWhitelistCondition(DefaultIpWhitelistProvider(ips))
    return await condition.should_perform_two_factor_authentication(context)


async def test_a_sign_in_from_a_listed_network_skips_the_step() -> None:
    assert not await _goes_through("10.1.2.3", ["10.0.0.0/8"])


async def test_a_sign_in_from_a_listed_address_skips_the_step() -> None:
    assert not await _goes_through("203.0.113.7", ["198.51.100.0/24", "203.0.113.7"])


async def test_a_sign_in_from_a_listed_ipv6_network_skips_the_step() -> None:
    assert not await _goes_through("2001:db8::1", ["2001:db8::/32"])


async def test_a_sign_in_from_an_address_off_the_list_goes_through_it() -> None:
    assert await _goes_through("203.0.113.7", ["10.0.0.0/8"])


async def test_an_empty_list_skips_nobody() -> None:
    assert await _goes_through("10.1.2.3", [])


async def test_a_blank_entry_skips_nobody() -> None:
    """An entry read from an unset variable must not open the list to every address."""
    assert await _goes_through("10.1.2.3", [""])


async def test_an_entry_that_names_no_address_skips_nobody() -> None:
    assert await _goes_through("10.1.2.3", ["10.0.0.0/33", "the office"])


async def test_a_sign_in_from_no_address_the_server_named_goes_through_it() -> None:
    assert await _goes_through(None, ["0.0.0.0/0"])


@pytest.mark.parametrize(
    "client",
    ["10.1.2.3", (), (7, 50000)],
    ids=["text", "nothing", "a number"],
)
async def test_a_client_the_server_did_not_report_as_an_address_goes_through_it(
    client: object,
) -> None:
    request = ServerRequest("GET", "https://testserver/login", server_params={"client": client})
    condition = IpWhitelistCondition(DefaultIpWhitelistProvider(["0.0.0.0/0"]))

    assert await condition.should_perform_two_factor_authentication(a_context(request=request))


async def test_the_list_is_asked_for_with_the_sign_ins_context() -> None:
    provider = _Provider(["10.0.0.0/8"])
    context = a_context(request=a_request("/login", "10.1.2.3"))

    _ = await IpWhitelistCondition(provider).should_perform_two_factor_authentication(context)

    assert provider.asked == [context]

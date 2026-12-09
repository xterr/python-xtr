"""The key a client's requests for options are counted under."""

from __future__ import annotations

import pytest
from xtr_http_message import ServerRequest

from xtr_security_webauthn._client_key import client_key


def _from(client: object) -> ServerRequest:
    return ServerRequest("POST", "https://testserver/", server_params={"client": client})


def test_an_ipv4_client_is_its_address() -> None:
    assert client_key(_from(("203.0.113.7", 4711))) == "203.0.113.7"


@pytest.mark.parametrize(
    "address",
    ["2001:db8:1:2:aaaa:bbbb:cccc:dddd", "2001:db8:1:2::1", "2001:DB8:1:2:FFFF:FFFF:FFFF:FFFF"],
)
def test_an_ipv6_client_is_the_64_network_it_belongs_to(address: str) -> None:
    assert client_key(_from((address, 443))) == "2001:db8:1:2::/64"


def test_ipv6_neighbours_in_other_64_networks_are_apart() -> None:
    assert client_key(_from(("2001:db8:1:3::1", 443))) != client_key(_from(("2001:db8:1:2::1", 1)))


def test_an_ipv4_mapped_address_reads_as_its_ipv4_address() -> None:
    assert client_key(_from(("::ffff:203.0.113.7", 443))) == "203.0.113.7"


@pytest.mark.parametrize("client", [None, "203.0.113.7", (), (7, 443)])
def test_a_server_naming_no_address_is_one_client(client: object) -> None:
    assert client_key(_from(client)) == ""


def test_a_name_that_is_no_address_is_kept_as_reported() -> None:
    assert client_key(_from(("testclient", 50000))) == "testclient"

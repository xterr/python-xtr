"""The address a request came from, as the server that accepted it reported it."""

from __future__ import annotations

import pytest
from xtr_http_message import ServerRequest

from xtr_http_foundation import client_address


def _arrived_from(client: object) -> ServerRequest:
    return ServerRequest("GET", "/", server_params={"client": client})


def test_it_returns_the_address_the_server_reported() -> None:
    assert client_address(_arrived_from(("127.0.0.1", 36842))) == "127.0.0.1"


def test_it_returns_no_address_when_the_server_said_nothing() -> None:
    assert client_address(ServerRequest("GET", "/")) == ""


@pytest.mark.parametrize("client", [None, (), ("",), (36842,), "127.0.0.1"])
def test_it_returns_no_address_when_the_server_reported_none_readable(client: object) -> None:
    assert client_address(_arrived_from(client)) == ""

"""Handing a served request the state bag the firewall parked what it learned on."""

from __future__ import annotations

from starlette.requests import Request

from tests.support.messages import make_message
from xtr_security_http.security_request_attributes import SecurityRequestAttributes
from xtr_security_http.util.state_bag import with_state_bag


def test_the_connections_state_bag_is_handed_on() -> None:
    bag: dict[str, object] = {"parked": True}
    connection = Request({"type": "http", "method": "POST", "path": "/", "state": bag})

    request = with_state_bag(make_message(method="POST"), connection)

    assert request.get_attribute(SecurityRequestAttributes.STATE_BAG) is bag


def test_a_connection_with_no_state_hands_on_an_empty_bag() -> None:
    connection = Request({"type": "http", "method": "POST", "path": "/"})

    request = with_state_bag(make_message(method="POST"), connection)

    assert request.get_attribute(SecurityRequestAttributes.STATE_BAG) == {}

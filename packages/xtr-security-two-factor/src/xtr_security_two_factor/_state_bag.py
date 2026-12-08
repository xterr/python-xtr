"""Handing a served request the state bag the firewall parked what it learned on.

The firewall's steps park what they learn about a request — the pending
sign-in, the session — on the request's state bag, the mapping the framework's
own request wraps on its connection's scope. The request the container hands an
endpoint or a route marker is a message built off the wire, without it; this
hands it on, so the step's routes and the markers of the application's pages
read the bag through the message as every step of the firewall does.
"""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import TYPE_CHECKING, cast

from xtr_security_http.security_request_attributes import SecurityRequestAttributes

if TYPE_CHECKING:
    from starlette.requests import HTTPConnection
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["with_state_bag"]


def with_state_bag(
    request: ServerRequestInterface,
    connection: HTTPConnection,
) -> ServerRequestInterface:
    """Return ``request`` carrying the state bag of ``connection``; an empty one if it has none."""
    state = connection.scope.get("state")
    bag: MutableMapping[str, object] = (
        cast("MutableMapping[str, object]", state) if isinstance(state, MutableMapping) else {}
    )
    return request.with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

"""Requests in a session, as a stateful firewall parks one, and the same session reattached."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_message import ServerRequest
from xtr_security_http._security_state import security_state_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["a_request", "a_state_bag", "in_a_session", "reattached"]


def a_request() -> ServerRequestInterface:
    """Return a request to the test server, in no session."""
    return ServerRequest("POST", "https://testserver/login/passkey", {})


def a_state_bag(session: Session) -> dict[str, object]:
    """Return a state bag with ``session`` parked on it, as a stateful firewall parks one."""
    bag: dict[str, object] = {}
    security_state_of(bag).attributes[SecurityRequestAttributes.SESSION] = session
    return bag


def in_a_session(session: Session) -> ServerRequestInterface:
    """Return a request with ``session`` parked on its state, as a stateful firewall parks one."""
    return a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, a_state_bag(session))


def reattached(storage: MemorySessionStorage, session: Session) -> Session:
    """Return the session a later request reattaches by ``session``'s cookie, loaded on use."""
    return Session(storage, cookie_value=session.get_id())

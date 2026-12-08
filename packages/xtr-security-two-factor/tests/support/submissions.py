"""What the second step is asked: a submission of its form, a session it answers in."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_http_foundation import MemorySessionStorage, Session
from xtr_http_message import ServerRequest
from xtr_security_http._security_state import security_state_of
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["FORM", "JSON", "a_submission", "in_a_session"]

#: The media type a browser submits a form in.
FORM: Final = "application/x-www-form-urlencoded"

#: The media type a client speaking JSON submits a document in.
JSON: Final = "application/json"


def a_submission(
    path: str = "/2fa_check",
    *,
    method: str = "POST",
    fields: Mapping[str, object] | None = None,
    media_type: str = FORM,
    query: Mapping[str, object] | None = None,
    headers: Mapping[str, str] | None = None,
) -> ServerRequestInterface:
    """Return a request to ``path`` on the test server, carrying ``fields`` as its parsed body."""
    request = ServerRequest(
        method,
        f"https://testserver{path}",
        {"Content-Type": media_type, **(headers or {})},
    )
    if fields is not None:
        request = request.with_parsed_body(dict(fields))
    if query is not None:
        request = request.with_query_params(dict(query))
    return request


def in_a_session(request: ServerRequestInterface) -> tuple[ServerRequestInterface, Session]:
    """Return ``request`` with a session parked on its state, as a stateful firewall parks one."""
    bag: dict[str, object] = {}
    session = Session(MemorySessionStorage())
    security_state_of(bag).attributes[SecurityRequestAttributes.SESSION] = session
    return request.with_attribute(SecurityRequestAttributes.STATE_BAG, bag), session

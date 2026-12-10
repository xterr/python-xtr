"""Telling a request the user's own page sent from one a foreign page forged.

A route changing what protects an account — a factor added or removed, a
passkey registered — is reached with the session cookie a browser sends with
whatever a foreign page makes it post. So such a route asks for proof the
request was not forged, one of two:

- a forgery token, from a header or the body's field, that the family's token
  manager says it minted under the route's token id — a header token is checked
  like any other, never trusted for being there;
- a body whose media type is exactly ``application/json``, read before its
  parameters and without regard to case. A browser sends that type from a
  foreign page only after a preflight the application's CORS policy answers,
  which a form, a multipart upload and ``text/plain`` — whatever its
  parameters say — never need. Nothing weaker counts: not a type merely
  mentioning JSON, not a body that happens to parse as JSON.

The second proof leans on the CORS policy: one that lets a foreign origin send
credentials to the route's path takes it away. With no token manager, or no
token id, only the second proof is left: such a route serves JSON clients alone.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Final, cast

from xtr_security_csrf import CsrfToken

from xtr_security_http._form_content_type import is_form_content_type
from xtr_security_http.util.json_answers import media_type_of

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_csrf import CsrfTokenManagerInterface

__all__ = ["DEFAULT_CSRF_HEADER", "is_unforged"]

DEFAULT_CSRF_HEADER: Final = "X-CSRF-Token"
"""The header a script sends the forgery token in, unless the route names another."""

_EXACT_JSON: Final = "application/json"
"""The one media type that proves a request was not forged by a foreign page's form."""


async def is_unforged(
    request: ServerRequestInterface,
    csrf_token_manager: CsrfTokenManagerInterface | None,
    *,
    token_id: str | None,
    parameter: str,
    header: str,
) -> bool:
    """Tell whether ``request`` proves it was not forged by a foreign page.

    Args:
        request: The request to weigh.
        csrf_token_manager: The family's token manager, or ``None`` when the
            application registers none — the caller resolves it, so this
            names no container.
        token_id: The id the route's forgery token is minted under, or
            ``None`` when its form carries none.
        parameter: The body field the token is posted under.
        header: The header a script sends the token in.
    """
    if media_type_of(request) == _EXACT_JSON:
        return True
    if token_id is None or csrf_token_manager is None:
        return False
    value = request.get_header_line(header)
    if value == "":
        value = await _posted_value(request, parameter)
    if value is None or value == "":
        return False
    return await csrf_token_manager.is_token_valid(CsrfToken(token_id, value))


async def _posted_value(request: ServerRequestInterface, name: str) -> str | None:
    """Return the text the body of ``request`` carries under ``name``, or ``None``.

    Only a body the kernel parses — a form, a document of a type naming JSON —
    is read, since a served request is born with its body unread; reading any
    other would buffer an upload for nothing. A value that is not text — a
    field repeated, a JSON number — is no token.
    """
    if is_form_content_type(request.get_header_line("Content-Type")) or (
        "json" in media_type_of(request)
    ):
        _ = await request.get_body().get_contents()
    body = request.get_parsed_body()
    if not isinstance(body, Mapping):
        return None
    value = cast("Mapping[str, object]", body).get(name)
    return value if isinstance(value, str) else None

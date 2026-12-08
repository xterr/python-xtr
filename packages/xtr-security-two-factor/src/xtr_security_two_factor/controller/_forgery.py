"""Telling a request the user's own page sent from one a foreign page forged.

The step's routes change what protects an account — a code sent, a factor
added or removed — and a browser sends its session cookie with whatever a
foreign page makes it post. So every action asks for proof the request was not
forged, one of two:

- a forgery token, from the form's field or a header, that the family's token
  manager says it minted under the route's token id — a header token is
  checked like any other, never trusted for being there;
- a body whose media type is exactly ``application/json``, parsed before its
  parameters and without regard to case. A browser sends that type from a
  foreign page only after a preflight the application's CORS policy answers,
  which a form, a multipart upload and ``text/plain`` — whatever its
  parameters say — never need. Nothing weaker counts: not a type merely
  mentioning JSON, not a body that happens to parse as JSON.

With no token manager registered, or a form carrying no token id, only the
second proof is left: such a deployment serves these actions to JSON clients
alone.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from xtr_security_csrf import CsrfToken

from xtr_security_two_factor.authenticator._submitted_parameters import submitted_value

from ._answers import media_type_of

if TYPE_CHECKING:
    from xtr_dependency_injection import ServiceLocator
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_csrf import CsrfTokenManagerInterface

__all__ = ["DEFAULT_CSRF_HEADER", "is_unforged"]

DEFAULT_CSRF_HEADER: Final = "X-CSRF-Token"
"""The header a script sends the forgery token in, unless the deployment names another."""

_EXACT_JSON: Final = "application/json"
"""The one media type that proves a request was not forged by a foreign page's form."""


async def is_unforged(
    request: ServerRequestInterface,
    csrf_token_managers: ServiceLocator[CsrfTokenManagerInterface],
    *,
    token_id: str | None,
    parameter: str,
    header: str,
) -> bool:
    """Tell whether ``request`` proves it was not forged by a foreign page.

    Args:
        request: The request to weigh.
        csrf_token_managers: The family's token manager, when one is
            registered.
        token_id: The id the route's forgery token is minted under, or
            ``None`` when its form carries none.
        parameter: The form field the token is posted under.
        header: The header a script sends the token in.
    """
    if media_type_of(request) == _EXACT_JSON:
        return True
    if token_id is None or None not in csrf_token_managers:
        return False
    value = request.get_header_line(header)
    if value == "":
        value = await submitted_value(request, parameter, post_only=True)
    if value is None or value == "":
        return False
    manager = await csrf_token_managers.get(None)
    return await manager.is_token_valid(CsrfToken(token_id, value))

"""Reading the values a code submission carries, by the names the form gives them.

The security family reads a submitted form's fields through readers of its own
it keeps to itself, so the second step reads its code and its forgery token
here, by the same rules: a body the kernel parses — a form, a JSON document — is
read before its fields are asked for, since a served request is born with its
body unread; only a mapping carries named fields; and the query string is read
first when the submission need not be a POST.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Final, cast

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["submitted_flag", "submitted_value"]

#: The media types a submitted form's body is encoded in.
_FORM_MEDIA_TYPES: Final = frozenset({"application/x-www-form-urlencoded", "multipart/form-data"})

#: The spellings a submitted field says yes with — the ones a checkbox and a
#: boolean form field are read by. Anything else reads as no.
_YES: Final = ("1", "true", "on", "yes")


async def submitted_value(
    request: ServerRequestInterface,
    name: str,
    *,
    post_only: bool,
) -> str | None:
    """Return the text ``request`` carries under ``name``, or ``None`` when it carries none.

    The body alone is read while the submission must be a POST; otherwise the
    query string first, then the body. A value that is not text at all — a
    field repeated, a JSON number — reads as no value: a code or a token is
    text, and anything else is no answer to the form.

    Args:
        request: The submission.
        name: The name the form gives the field.
        post_only: Whether the submission must be a POST, its fields in its
            body.
    """
    if not post_only:
        asked = request.get_query_params().get(name)
        if asked is not None:
            return asked if isinstance(asked, str) else None
    body = await _parsed_body_of(request)
    if not isinstance(body, Mapping):
        return None
    value = cast("Mapping[str, object]", body).get(name)
    return value if isinstance(value, str) else None


async def submitted_flag(
    request: ServerRequestInterface,
    name: str,
    *,
    post_only: bool,
) -> bool:
    """Tell whether ``request`` says yes under ``name``: a ticked checkbox, a JSON ``true``.

    Read where :func:`submitted_value` reads, by the spellings a boolean
    field is read by — ``1``, ``true``, ``on``, ``yes``, without regard to
    case — and a JSON body's own ``true`` and ``1``. Anything else, and no
    field at all, says no.
    """
    if not post_only:
        asked = request.get_query_params().get(name)
        if asked is not None:
            return _says_yes(asked)
    body = await _parsed_body_of(request)
    if not isinstance(body, Mapping):
        return False
    return _says_yes(cast("Mapping[str, object]", body).get(name))


def _says_yes(value: object) -> bool:
    """Tell whether ``value`` is one of the spellings of yes."""
    match value:
        case bool():
            return value
        case int():
            return value == 1
        case str():
            return value.lower() in _YES
        case _:
            return False


async def _parsed_body_of(request: ServerRequestInterface) -> object | None:
    """Return what the body of ``request`` parsed into, reading it first when it is parsed.

    Only a body the kernel parses — a form, a JSON document — is read: any
    other carries no named field to find, and reading it would buffer an
    upload for nothing.
    """
    media_type = request.get_header_line("Content-Type").partition(";")[0].strip().lower()
    if media_type in _FORM_MEDIA_TYPES or "json" in media_type:
        _ = await request.get_body().get_contents()
    return request.get_parsed_body()

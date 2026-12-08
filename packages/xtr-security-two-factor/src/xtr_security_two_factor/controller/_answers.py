"""Answering a request of the step's routes: JSON to a client speaking it, a redirect to a form.

Every route the step serves answers the same two ways. A client speaking JSON —
its body is JSON, or its ``Accept`` prefers it — gets a JSON document: the
result, or an error code with a generic message in the user's language. A form
a browser posted gets a ``303`` to the page showing it, where the outcome is
read once. The choice only picks the answer's shape: no guard reads it.

Every answer is kept out of every cache: each belongs to the one user it was
given to, and one may carry a secret.
"""

from __future__ import annotations

import json
from http import HTTPStatus
from typing import TYPE_CHECKING, Final

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_translation_contracts import TranslatorInterface

__all__ = [
    "error_answer",
    "json_answer",
    "media_type_of",
    "not_found",
    "see_other",
    "wants_json",
]

_JSON: Final = "application/json"
"""The media type of a JSON document."""

_JSON_SUFFIX: Final = "+json"
"""What the name of a media type built on JSON ends with."""

_UNCACHED: Final = {"cache-control": "no-store", "pragma": "no-cache"}
"""The headers keeping an answer out of a shared cache and the browser's: ``no-store``
for HTTP/1.1, ``no-cache`` for an older intermediary."""


def media_type_of(request: ServerRequestInterface) -> str:
    """Return the media type of the body ``request`` carries, its parameters left out."""
    return request.get_header_line("Content-Type").partition(";")[0].strip().lower()


def wants_json(request: ServerRequestInterface) -> bool:
    """Tell whether to answer ``request`` in JSON: a JSON body, or an ``Accept`` preferring it."""
    if _is_json(media_type_of(request)):
        return True
    return _is_json(_preferred(request.get_header_line("Accept")))


def _is_json(media_type: str) -> bool:
    """Tell whether ``media_type`` names JSON, a type built on it included."""
    return media_type == _JSON or media_type.endswith(_JSON_SUFFIX)


def _preferred(accept: str) -> str:
    """Return the media range an ``Accept`` header weighs highest, the first among equals."""
    preferred, weight = "", -1.0
    for listed in accept.split(","):
        media_range, *parameters = listed.split(";")
        media_range = media_range.strip().lower()
        if not media_range:
            continue
        quality = 1.0
        for parameter in parameters:
            name, _, value = parameter.partition("=")
            if name.strip().lower() == "q":
                try:
                    quality = float(value.strip())
                except ValueError:
                    quality = 0.0
        if quality > weight:
            preferred, weight = media_range, quality
    return preferred


async def json_answer(
    response: Response,
    status: int,
    document: Mapping[str, object],
) -> Response:
    """Return ``response`` answering with ``status`` and ``document`` as its JSON body."""
    answered = response.with_status(status).with_header("content-type", _JSON)
    for name, value in _UNCACHED.items():
        answered = answered.with_header(name, value)
    _ = await answered.get_body().write(json.dumps(document, separators=(",", ":")).encode())
    return answered


async def error_answer(  # noqa: PLR0913 -- the status, the error, its message, how it is translated, and the wait
    response: Response,
    status: int,
    error: str,
    message: str,
    translator: TranslatorInterface | None,
    *,
    retry_after: int | None = None,
) -> Response:
    """Return ``response`` answering with ``error``, its generic ``message`` in the user's language.

    The message is a key of the step's translation domain, translated when a
    translator is given and sent as written otherwise. A wait is told twice:
    in the document, and in the ``Retry-After`` header a client library reads.
    """
    document: dict[str, object] = {
        "error": error,
        "message": message
        if translator is None
        else translator.trans(message, None, TwoFactorError.TRANSLATION_DOMAIN),
    }
    if retry_after is not None:
        document["retry_after"] = retry_after
    answered = await json_answer(response, status, document)
    if retry_after is not None:
        answered = answered.with_header("retry-after", str(retry_after))
    return answered


def see_other(response: Response, location: str) -> Response:
    """Return ``response`` sending the browser on to ``location`` with a ``303``."""
    answered = response.with_status(HTTPStatus.SEE_OTHER).with_header("location", location)
    for name, value in _UNCACHED.items():
        answered = answered.with_header(name, value)
    return answered


def not_found(response: Response) -> Response:
    """Return ``response`` answering ``404``, as a server that never had the route would."""
    return response.with_status(HTTPStatus.NOT_FOUND)

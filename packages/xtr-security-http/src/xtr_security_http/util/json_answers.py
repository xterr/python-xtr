"""Answering a route of the security family with a JSON document, kept out of every cache.

A route that changes or shows what protects an account — a second factor, a
passkey — answers the one client that asked, and an answer may carry a secret
or tell whose account it is. Neither a shared cache nor the browser may keep it
to replay, so every answer written here carries ``no-store``, and
``no-cache`` for an older intermediary. The packages serving such routes
answer through these helpers, so a route of the application's own answers the
same way theirs do.
"""

from __future__ import annotations

import json
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface

__all__ = [
    "UNCACHED",
    "json_answer",
    "json_response",
    "media_type_of",
    "uncached",
    "wants_json",
    "written_as_json",
]

UNCACHED: Final[Mapping[str, str]] = MappingProxyType(
    {"cache-control": "no-store", "pragma": "no-cache"},
)
"""The headers keeping an answer out of a shared cache and the browser's.

``no-store`` for HTTP/1.1, ``no-cache`` for an older intermediary that reads
only ``Pragma``. Read-only: every route answers with the same pair.
"""

_JSON: Final = "application/json"
"""The media type of a JSON document."""

_JSON_SUFFIX: Final = "+json"
"""What the name of a media type built on JSON ends with."""


def uncached[ResponseT: ResponseInterface](response: ResponseT) -> ResponseT:
    """Return ``response`` carrying the headers that keep it out of every cache."""
    for name, value in UNCACHED.items():
        response = response.with_header(name, value)
    return response


async def written_as_json[ResponseT: ResponseInterface](
    response: ResponseT,
    document: Mapping[str, object],
) -> ResponseT:
    """Return ``response`` carrying ``document`` as its JSON body, out of every cache.

    The document is written the way the framework writes a JSON response —
    compact separators, no padding — so a client reads the bytes it expects.
    """
    answered = uncached(response.with_header("content-type", _JSON))
    _ = await answered.get_body().write(json.dumps(document, separators=(",", ":")).encode())
    return answered


async def json_answer[ResponseT: ResponseInterface](
    response: ResponseT,
    status: int,
    document: Mapping[str, object],
) -> ResponseT:
    """Return ``response`` answering with ``status`` and ``document`` as its JSON body.

    A route is handed the response it answers through, so the answer keeps
    whatever the kernel set on it before.
    """
    return await written_as_json(response.with_status(status), document)


async def json_response(
    response_factory: ResponseFactoryInterface,
    status: int,
    document: Mapping[str, object],
) -> ResponseInterface:
    """Return a new response answering with ``status`` and ``document`` as its JSON body.

    Args:
        response_factory: Builds the response, so the caller names no class —
            a firewall step answering before any route runs has no response
            handed to it.
        status: The status code the answer carries.
        document: The JSON object the answer carries.
    """
    return await written_as_json(response_factory.create_response(status), document)


def media_type_of(request: ServerRequestInterface) -> str:
    """Return the media type of the body ``request`` carries, its parameters left out.

    Lower-cased and stripped, so a comparison against one media type is exact:
    ``Application/JSON; charset=utf-8`` reads ``application/json``.
    """
    return request.get_header_line("Content-Type").partition(";")[0].strip().lower()


def wants_json(request: ServerRequestInterface) -> bool:
    """Tell whether to answer ``request`` in JSON: a JSON body, or an ``Accept`` preferring it.

    It only picks the answer's shape — JSON for a script, a redirect for a form
    a browser posted — and proves nothing: a route never guards on it.
    """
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

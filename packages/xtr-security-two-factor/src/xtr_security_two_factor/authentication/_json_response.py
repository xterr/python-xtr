"""Answering a request of the second step with a JSON document, kept out of every cache."""

from __future__ import annotations

import json
from types import MappingProxyType
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ResponseInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface

__all__ = ["UNCACHED", "json_response", "uncached", "written_as_json"]

UNCACHED: Final[Mapping[str, str]] = MappingProxyType(
    {"cache-control": "no-store", "pragma": "no-cache"},
)
"""The headers keeping an answer out of a shared cache and the browser's.

Every answer of the step belongs to the one client it was given to, and one may
carry a secret, so neither a shared cache nor the browser keeps it to replay:
``no-store`` for HTTP/1.1, ``no-cache`` for an older intermediary.
"""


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
    answered = uncached(response.with_header("content-type", "application/json"))
    _ = await answered.get_body().write(json.dumps(document, separators=(",", ":")).encode())
    return answered


async def json_response(
    response_factory: ResponseFactoryInterface,
    status: int,
    document: Mapping[str, object],
) -> ResponseInterface:
    """Return a response answering with ``status`` and ``document`` as its JSON body.

    Args:
        response_factory: Builds the response, so the step names no class.
        status: The status code the answer carries.
        document: The JSON object the answer carries.
    """
    return await written_as_json(response_factory.create_response(status), document)

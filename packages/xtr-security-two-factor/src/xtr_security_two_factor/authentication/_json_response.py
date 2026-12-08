"""Answering a request of the second step with a JSON document."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_message_contracts import ResponseInterface
    from xtr_http_message_contracts.factory import ResponseFactoryInterface

__all__ = ["json_response"]

#: The headers every JSON answer of the step carries. A sign-in's answer
#: belongs to the one client it was given to, so neither a shared cache nor
#: the browser keeps it to replay: ``no-store`` for HTTP/1.1, ``no-cache`` for
#: an older intermediary.
_HEADERS: Final = {
    "content-type": "application/json",
    "cache-control": "no-store",
    "pragma": "no-cache",
}


async def json_response(
    response_factory: ResponseFactoryInterface,
    status: int,
    document: Mapping[str, object],
) -> ResponseInterface:
    """Return a response answering with ``status`` and ``document`` as its JSON body.

    The document is written the way the framework writes a JSON response —
    compact separators, no padding — so a client reads the bytes it expects.

    Args:
        response_factory: Builds the response, so the step names no class.
        status: The status code the answer carries.
        document: The JSON object the answer carries.
    """
    response = response_factory.create_response(status)
    for name, value in _HEADERS.items():
        response = response.with_header(name, value)
    _ = await response.get_body().write(json.dumps(document, separators=(",", ":")).encode())
    return response

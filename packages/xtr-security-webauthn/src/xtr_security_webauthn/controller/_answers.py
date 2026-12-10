"""Answering a request of the passkey routes, and reading what it posted.

Every answer is JSON a script reads, kept out of every cache: each belongs to
the one user it was given to. A refusal carries an error code and a generic
English message; a wait is told twice — in the document, and in the
``Retry-After`` header a client library reads.
"""

from __future__ import annotations

import json
from http import HTTPStatus
from typing import TYPE_CHECKING, Final, cast

from xtr_security_http.util import json_answer, uncached

from xtr_security_webauthn.public_key_credential_loader import MAX_CREDENTIAL_SIZE

if TYPE_CHECKING:
    from xtr_http_kernel.bridge import Response
    from xtr_http_message_contracts import ServerRequestInterface

__all__ = ["error_answer", "not_found", "posted_object"]

_MAX_BODY: Final = MAX_CREDENTIAL_SIZE + 1024
"""The most a route reads of a body: a credential at its largest, and a label beside it."""


async def error_answer(
    response: Response,
    status: int,
    error: str,
    message: str,
    *,
    retry_after: int | None = None,
) -> Response:
    """Return ``response`` answering ``status`` with ``error`` and its generic ``message``."""
    document: dict[str, object] = {"error": error, "message": message}
    if retry_after is not None:
        document["retry_after"] = retry_after
    answered = await json_answer(response, status, document)
    if retry_after is not None:
        answered = answered.with_header("retry-after", str(retry_after))
    return answered


def not_found(response: Response) -> Response:
    """Return ``response`` answering ``404``, as a server that never had the route would."""
    return uncached(response.with_status(HTTPStatus.NOT_FOUND))


async def posted_object(request: ServerRequestInterface) -> dict[str, object] | None:
    """Return the JSON object ``request`` posted, or ``None`` when it posted none.

    A body larger than any credential with its label is not read.
    """
    body = await request.get_body().get_contents()
    if len(body) > _MAX_BODY:
        return None
    try:
        document = cast("object", json.loads(body))
    except ValueError, RecursionError:
        return None
    return cast("dict[str, object]", document) if isinstance(document, dict) else None

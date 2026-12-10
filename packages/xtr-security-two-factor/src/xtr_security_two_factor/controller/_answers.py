"""Answering a request of the step's routes: JSON to a client speaking it, a redirect to a form.

Every route the step serves answers the same two ways. A client speaking JSON —
its body is JSON, or its ``Accept`` prefers it — gets a JSON document: the
result, or an error code with a generic message in the user's language. A form
a browser posted gets a ``303`` to the page showing it, where the outcome is
read once. The choice only picks the answer's shape: no guard reads it.

Every answer is kept out of every cache: each belongs to the one user it was
given to, and one may carry a secret. The JSON answers and the headers are the
family's (``xtr_security_http.util``); what is the step's own is here — the
error translated in its domain, the redirect back to its page, and the
``404`` of a route turned off.
"""

from __future__ import annotations

from http import HTTPStatus
from typing import TYPE_CHECKING

from xtr_security_http.util import json_answer, uncached

from xtr_security_two_factor.exception.two_factor_error import TwoFactorError

if TYPE_CHECKING:
    from xtr_http_kernel.bridge import Response
    from xtr_translation_contracts import TranslatorInterface

__all__ = ["error_answer", "not_found", "see_other"]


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
    return uncached(response.with_status(HTTPStatus.SEE_OTHER).with_header("location", location))


def not_found(response: Response) -> Response:
    """Return ``response`` answering ``404``, as a server that never had the route would."""
    return response.with_status(HTTPStatus.NOT_FOUND)

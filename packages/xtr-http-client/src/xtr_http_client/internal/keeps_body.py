"""Whether the response to a request keeps its body to be read again."""

from __future__ import annotations

from typing import TYPE_CHECKING

from .unbuffered_body import UnbufferedBody

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_http_client_contracts import HttpResponseInterface

__all__ = ["keeps_body", "response_keeps_body"]


def keeps_body(options: Mapping[str, object]) -> bool:
    """Whether the response to a request made with ``options`` keeps its body.

    It does unless ``buffer`` is ``False``: a body not kept is read once, by
    the caller alone, so whatever passes the response on — and anything that
    traces or retries it — has to know to leave it unread.

    Args:
        options: The options the request was made with.

    Returns:
        ``True`` when the body is kept to be read again.
    """
    return options.get("buffer") is not False


def response_keeps_body(response: HttpResponseInterface, options: Mapping[str, object]) -> bool:
    """Whether ``response`` keeps its body, for a client that wraps the one it came from.

    A wrapping client sees the options a request was handed to it with, not
    the defaults of the client beneath it, which may be what said
    ``buffer=False``. So the body itself is asked too: one read once is not
    kept, whoever asked for it.

    Args:
        response: What the wrapped client answered with.
        options: The options the request was handed over with.

    Returns:
        ``True`` when the body is kept to be read again.
    """
    return keeps_body(options) and not isinstance(response.get_body(), UnbufferedBody)

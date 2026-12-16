"""A builder was asked for a document before it had everything the route needs."""

from __future__ import annotations

from typing import final

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["MissingRequiredFieldError"]


@final
class MissingRequiredFieldError(GotenbergRuntimeError):
    """A builder was asked for a document before it had everything the route needs.

    No file to convert, no URL to print, no stage for a pipe: raised before the request is
    sent, naming what is missing, rather than leaving Gotenberg to refuse it.
    """

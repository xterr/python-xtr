"""Gotenberg answered a request with an error."""

from __future__ import annotations

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["ClientError"]


class ClientError(GotenbergRuntimeError):
    """Gotenberg answered a request with an error status instead of a document.

    Gotenberg explains every refusal in a short plain-text message — the form field, stage or
    header at fault, the page that failed to load, the queue that is full — so the message
    carries it rather than a bare status code.
    """

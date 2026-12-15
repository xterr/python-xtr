"""A value Gotenberg takes as JSON could not be encoded."""

from __future__ import annotations

from typing import final

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["JsonEncodingError"]


@final
class JsonEncodingError(GotenbergRuntimeError):
    """A value Gotenberg takes as JSON could not be encoded.

    Stages, cookies, extra headers and metadata travel as JSON form fields. One holding
    something JSON has no form for cannot be written, so the request is not sent.
    """

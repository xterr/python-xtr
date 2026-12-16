"""A part of the request could not be rendered from its template."""

from __future__ import annotations

from typing import final

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["PartRenderingError"]


@final
class PartRenderingError(GotenbergRuntimeError):
    """A part of the request could not be rendered from its template.

    The page, its header and its footer are each rendered from a template of their own. The
    rendering error is kept as the cause and the message names the part, so a broken template
    is found without guessing which of the three it was.
    """

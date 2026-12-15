"""A processor could not take the document Gotenberg sent back."""

from __future__ import annotations

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["ProcessorError"]


class ProcessorError(GotenbergRuntimeError):
    """A processor could not take the document Gotenberg sent back.

    The file could not be written, the storage refused it, the stream was already read.
    Whatever the processor had written of the document is removed before this is raised, so a
    failure never leaves half a file behind.
    """

"""Something only known once a document is being made went wrong."""

from __future__ import annotations

from .gotenberg_error import GotenbergError

__all__ = ["GotenbergRuntimeError"]


class GotenbergRuntimeError(GotenbergError, RuntimeError):
    """Something only known once a document is being made went wrong.

    The code is sound, but what it met at run time was not: a setting the application has to
    supply was never given, a value could not be sent, or Gotenberg refused the request. Each
    narrower error of this package that is about a run, not about the code, derives from it.
    """

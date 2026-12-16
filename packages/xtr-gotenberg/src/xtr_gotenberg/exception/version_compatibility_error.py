"""The Gotenberg server is older than this library can talk to."""

from __future__ import annotations

from typing import final

from .gotenberg_runtime_error import GotenbergRuntimeError

__all__ = ["VersionCompatibilityError"]


@final
class VersionCompatibilityError(GotenbergRuntimeError):
    """The Gotenberg server is older than this library can talk to.

    The routes and form fields this library sends are those of Gotenberg 9; an older server
    answers them with errors that say nothing about the version, so the version is checked
    first and named here instead.
    """

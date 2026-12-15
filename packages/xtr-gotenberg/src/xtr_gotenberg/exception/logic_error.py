"""This library was used in a way that cannot work."""

from __future__ import annotations

from .gotenberg_error import GotenbergError

__all__ = ["LogicError"]


class LogicError(GotenbergError, RuntimeError):
    """This library was used in a way that cannot work, whatever Gotenberg answers.

    A mistake in the code that drives a builder, not in a request or its answer: retrying it
    changes nothing, so the code has to change.
    """

"""This library was used in a way that cannot work."""

from __future__ import annotations

from .jinja_error import JinjaError

__all__ = ["LogicError"]


class LogicError(JinjaError, RuntimeError):
    """This library was used in a way that cannot work, whatever a template says.

    Two extensions registering the same filter name, an environment left without a
    template loader: each is a mistake in the code or the configuration, so retrying it
    changes nothing.
    """

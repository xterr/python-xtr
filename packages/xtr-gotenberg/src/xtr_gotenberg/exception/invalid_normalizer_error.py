"""A builder declares a form field or header writer that cannot write it."""

from __future__ import annotations

from typing import final

from .logic_error import LogicError

__all__ = ["InvalidNormalizerError"]


@final
class InvalidNormalizerError(LogicError):
    """A builder declares a form field or header writer that cannot write it.

    The mistake is in the builder class itself, so it shows up the first time the class
    builds a request, whatever values it was given.
    """

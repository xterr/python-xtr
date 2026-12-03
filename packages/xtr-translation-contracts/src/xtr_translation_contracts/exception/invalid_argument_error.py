"""An argument the translator cannot work with."""

from __future__ import annotations

from .translation_error import TranslationError

__all__ = ["InvalidArgumentError"]


class InvalidArgumentError(TranslationError, ValueError):
    """The call was refused for something it asked for.

    A locale holding characters no locale may, or a plural message none of whose forms covers
    the count it was given. The same call with a corrected argument would go through.

    Also a :class:`ValueError`, so code that already guards the arguments it passes with
    ``except ValueError`` keeps working without learning a new exception.
    """

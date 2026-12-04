"""A translation file that is not there."""

from __future__ import annotations

from xtr_translation_contracts import TranslationError

__all__ = ["NotFoundResourceError"]


class NotFoundResourceError(TranslationError, ValueError):
    """A loader was pointed at a file that does not exist, or at something that is no file.

    Also a :class:`ValueError`: the path handed to the loader is what is wrong.
    """

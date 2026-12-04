"""A translation file that cannot be read."""

from __future__ import annotations

from xtr_translation_contracts import TranslationError

__all__ = ["InvalidResourceError"]


class InvalidResourceError(TranslationError, ValueError):
    """A translation file exists but does not hold messages a loader can read.

    Malformed markup, a document refused by its schema, a structure the format does not
    allow. Also a :class:`ValueError`: the content handed to the loader is what is wrong.
    """

"""The translation library used in a way that cannot work."""

from __future__ import annotations

from xtr_translation_contracts import TranslationError

__all__ = ["LogicError"]


class LogicError(TranslationError):
    """A mistake in the code or the configuration, which retrying cannot fix.

    Merging catalogues of two locales, a chain of fallback catalogues coming back to a locale
    it already passed through, a provider scheme nothing serves.
    """

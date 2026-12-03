"""Every error this library raises, all deriving from the contract's :class:`TranslationError`.

:class:`TranslationError` is the contract's own, re-exported so a caller catching it from here
catches exactly what a library written against ``xtr-translation-contracts`` catches.
"""

from __future__ import annotations

from xtr_translation_contracts import TranslationError

__all__ = ["TranslationError"]

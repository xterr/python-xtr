"""The translator that translates nothing."""

from __future__ import annotations

from typing import final

from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface, TranslatorMixin

__all__ = ["IdentityTranslator"]


@final
class IdentityTranslator(TranslatorMixin, TranslatorInterface, LocaleAwareInterface):
    """Answers every message with itself, plural form chosen and parameters written in.

    What a message reads as when there is nothing to translate it with: formatting a text
    already in the right language, or code that needs a translator but not translations.
    """

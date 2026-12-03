"""The translation contract: what code with messages to translate depends on, and nothing more.

A library whose messages reach people should not decide where their translations come from. It
hands a translator a message and its parameters and gets back the text in the locale asked for;
which catalogues, which file formats and which fallback locales stand behind that answer is the
application's choice. Depending on this package costs a library nothing else: it has no
dependencies of its own.
"""

from __future__ import annotations

from .exception import InvalidArgumentError, TranslationError
from .locale_aware_interface import LocaleAwareInterface
from .replace_parameters import replace_parameters
from .translatable_interface import TranslatableInterface
from .translator_interface import TranslatorInterface
from .translator_mixin import TranslatorMixin

__all__ = [
    "InvalidArgumentError",
    "LocaleAwareInterface",
    "TranslatableInterface",
    "TranslationError",
    "TranslatorInterface",
    "TranslatorMixin",
    "replace_parameters",
]

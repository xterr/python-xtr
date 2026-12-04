from __future__ import annotations

from xtr_translation.exception import LogicError, TranslationError


def test_it_is_a_translation_error() -> None:
    assert issubclass(LogicError, TranslationError)

from __future__ import annotations

from xtr_translation.exception import NotFoundResourceError, TranslationError


def test_it_is_a_translation_error_and_a_value_error() -> None:
    assert issubclass(NotFoundResourceError, TranslationError)
    assert issubclass(NotFoundResourceError, ValueError)

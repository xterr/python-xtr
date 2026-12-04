from __future__ import annotations

from xtr_translation_contracts import TranslationError
from xtr_translation_contracts.exception import TranslationError as ExceptionPackageError


def test_it_is_an_exception_every_translation_error_derives_from() -> None:
    assert issubclass(TranslationError, Exception)


def test_the_package_root_exports_the_error_the_exception_package_defines() -> None:
    assert TranslationError is ExceptionPackageError

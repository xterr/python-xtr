from __future__ import annotations

from xtr_translation_contracts import InvalidArgumentError as RootExportedError
from xtr_translation_contracts.exception import InvalidArgumentError, TranslationError


def test_it_is_a_translation_error() -> None:
    assert issubclass(InvalidArgumentError, TranslationError)


def test_it_is_also_a_value_error() -> None:
    assert issubclass(InvalidArgumentError, ValueError)


def test_the_package_root_exports_the_error_the_exception_package_defines() -> None:
    assert RootExportedError is InvalidArgumentError

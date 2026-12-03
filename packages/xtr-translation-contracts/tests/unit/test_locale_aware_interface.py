"""The locale-aware contract is checkable at runtime by shape alone."""

from __future__ import annotations

from xtr_translation_contracts import LocaleAwareInterface


class _Conforming:
    _locale: str = "en"

    def set_locale(self, locale: str) -> None:
        self._locale = locale

    def get_locale(self) -> str:
        return self._locale


def test_a_class_with_both_locale_methods_satisfies_the_contract() -> None:
    assert isinstance(_Conforming(), LocaleAwareInterface)


def test_an_object_without_them_does_not() -> None:
    assert not isinstance(object(), LocaleAwareInterface)

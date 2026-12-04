"""The translatable contract is checkable at runtime by shape alone."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_translation_contracts import TranslatableInterface

if TYPE_CHECKING:
    from xtr_translation_contracts import TranslatorInterface


class _Conforming:
    def trans(self, translator: TranslatorInterface, locale: str | None = None) -> str:
        return translator.trans("message", locale=locale)


def test_a_class_with_trans_satisfies_the_contract() -> None:
    assert isinstance(_Conforming(), TranslatableInterface)


def test_an_object_without_trans_does_not() -> None:
    assert not isinstance(object(), TranslatableInterface)

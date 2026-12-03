"""The translator contract is checkable at runtime by shape alone."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_translation_contracts import TranslatorInterface

if TYPE_CHECKING:
    from collections.abc import Mapping


class _Conforming:
    def trans(
        self,
        id: str,  # noqa: A002 — the name every translator call uses.
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        del parameters, domain, locale
        return id

    def get_locale(self) -> str:
        return "en"


def test_a_class_with_trans_and_get_locale_satisfies_the_contract() -> None:
    assert isinstance(_Conforming(), TranslatorInterface)


def test_an_object_without_those_methods_does_not() -> None:
    assert not isinstance(object(), TranslatorInterface)

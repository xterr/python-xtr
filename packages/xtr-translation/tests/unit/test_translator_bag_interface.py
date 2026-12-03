"""The translator bag contract is checkable at runtime by shape alone."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface


class _Conforming:
    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        return MessageCatalogue(locale or "en")

    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        return []


def test_a_class_with_both_methods_satisfies_the_contract() -> None:
    assert isinstance(_Conforming(), TranslatorBagInterface)


def test_an_object_without_them_does_not() -> None:
    assert not isinstance(object(), TranslatorBagInterface)

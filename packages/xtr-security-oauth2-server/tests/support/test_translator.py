"""The catalogue translator keeps the translation contract, and reads its catalogue."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, override

from xtr_translation_contracts.testing import TranslatorTestCase

from tests.support.translator import CatalogueTranslator

if TYPE_CHECKING:
    from xtr_translation_contracts import TranslatorInterface


class TestCatalogueTranslator(TranslatorTestCase):
    __test__: ClassVar[bool] = True

    @override
    def create_translator(self) -> TranslatorInterface:
        return CatalogueTranslator()


def test_a_catalogued_message_is_translated_in_its_domain_only() -> None:
    translator = CatalogueTranslator({"security": {"Hi %name%.": "Salut %name%."}})

    assert translator.trans("Hi %name%.", {"%name%": "Ada"}, "security") == "Salut Ada."
    assert translator.trans("Hi %name%.", {"%name%": "Ada"}, "messages") == "Hi Ada."

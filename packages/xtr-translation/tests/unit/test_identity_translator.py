"""The translator that translates nothing, run through the contracts' conformance suite."""

from __future__ import annotations

from typing import ClassVar, override

from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface
from xtr_translation_contracts.testing import TranslatorTestCase

from xtr_translation.identity_translator import IdentityTranslator


class TestIdentityTranslator(TranslatorTestCase):
    """The conformance suite, run against the identity translator."""

    __test__: ClassVar[bool] = True

    @override
    def create_translator(self) -> TranslatorInterface:
        return IdentityTranslator()


def test_it_is_a_locale_aware_translator() -> None:
    translator = IdentityTranslator()

    assert isinstance(translator, TranslatorInterface)
    assert isinstance(translator, LocaleAwareInterface)


def test_the_message_comes_back_untranslated() -> None:
    assert IdentityTranslator().trans("Hello %name%", {"%name%": "Ada"}, "messages") == "Hello Ada"


def test_the_locale_starts_at_en_and_follows_set_locale() -> None:
    translator = IdentityTranslator()

    assert translator.get_locale() == "en"
    translator.set_locale("fr")
    assert translator.get_locale() == "fr"

"""The logging translator: what it reports about the messages it is asked for."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface

from tests.support.recording_logger import RecordingLogger
from xtr_translation.loader import ArrayLoader
from xtr_translation.logging_translator import LoggingTranslator
from xtr_translation.translator import Translator
from xtr_translation.translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface


def _translator() -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foo (en)"}, "en")
    translator.add_resource("array", {"bar": "bar (fr)"}, "fr")
    translator.set_fallback_locales(["fr"])
    return translator


def test_a_missing_translation_is_logged_as_a_warning() -> None:
    logger = RecordingLogger()

    _ = LoggingTranslator(Translator("ar"), logger).trans("bar")

    assert logger.records == [
        ("warning", "Translation not found.", {"id": "bar", "domain": "messages", "locale": "ar"})
    ]


def test_a_translation_read_from_a_fallback_is_logged_for_debugging() -> None:
    logger = RecordingLogger()

    translated = LoggingTranslator(_translator(), logger).trans("bar", domain="messages")

    assert translated == "bar (fr)"
    assert logger.records == [
        (
            "debug",
            "Translation found in a fallback catalogue.",
            {"id": "bar", "domain": "messages", "locale": "en"},
        )
    ]


def test_a_defined_translation_logs_nothing() -> None:
    logger = RecordingLogger()

    translated = LoggingTranslator(_translator(), logger).trans("foo")

    assert translated == "foo (en)"
    assert logger.records == []


def test_a_locale_change_is_logged_for_debugging() -> None:
    logger = RecordingLogger()
    translator = LoggingTranslator(_translator(), logger)

    translator.set_locale("fr")

    assert translator.get_locale() == "fr"
    assert logger.records == [
        (
            "debug",
            'The locale of the translator has changed from "{previous}" to "{locale}".',
            {"previous": "en", "locale": "fr"},
        )
    ]


def test_setting_the_same_locale_logs_nothing() -> None:
    logger = RecordingLogger()
    translator = LoggingTranslator(_translator(), logger)

    translator.set_locale("en")

    assert logger.records == []


def test_catalogues_come_from_the_wrapped_translator() -> None:
    inner = _translator()
    translator = LoggingTranslator(inner, RecordingLogger())

    catalogue = translator.get_catalogue("en")

    assert catalogue is inner.get_catalogue("en")
    assert translator.get_catalogues() == inner.get_catalogues()


def test_the_fallback_locales_are_the_wrapped_translators() -> None:
    assert LoggingTranslator(_translator(), RecordingLogger()).get_fallback_locales() == ["fr"]


def test_a_wrapped_translator_without_fallback_locales_has_none() -> None:
    assert LoggingTranslator(_BagOnly(), RecordingLogger()).get_fallback_locales() == []


def test_it_is_a_locale_aware_translator_bag() -> None:
    translator = LoggingTranslator(Translator("en"), RecordingLogger())

    assert isinstance(translator, TranslatorInterface)
    assert isinstance(translator, TranslatorBagInterface)
    assert isinstance(translator, LocaleAwareInterface)


@final
class _BagOnly:
    """A wrapped translator with the three interfaces and nothing else."""

    def __init__(self) -> None:
        self._inner = Translator("en")

    def trans(
        self,
        id: str,  # noqa: A002 — the interface's own name.
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        return self._inner.trans(id, parameters, domain, locale)

    def get_locale(self) -> str:
        return self._inner.get_locale()

    def set_locale(self, locale: str) -> None:
        self._inner.set_locale(locale)

    def get_catalogue(self, locale: str | None = None) -> MessageCatalogueInterface:
        return self._inner.get_catalogue(locale)

    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        return self._inner.get_catalogues()

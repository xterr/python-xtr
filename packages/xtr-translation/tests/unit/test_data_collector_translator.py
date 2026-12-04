"""The data-collecting translator: every message asked for, with how it was resolved."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

import pytest
from xtr_service_contracts import ResetInterface
from xtr_translation_contracts import LocaleAwareInterface, TranslatorInterface

from xtr_translation.data_collector_translator import DataCollectorTranslator
from xtr_translation.identity_translator import IdentityTranslator
from xtr_translation.loader import ArrayLoader, JsonFileLoader
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.translatable_message import TranslatableMessage
from xtr_translation.translator import Translator
from xtr_translation.translator_bag_interface import TranslatorBagInterface

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface


def _translator() -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foo (en)"}, "en")
    translator.add_resource("array", {"bar": "bar (fr)"}, "fr")
    translator.add_resource("array", {"bar_ru": "bar (ru)"}, "ru")
    return translator


def _message(  # noqa: PLR0913 — one keyword per field of a collected message.
    *,
    id: str,  # noqa: A002 — the field's own name.
    translation: str,
    fallback_locale: str | None,
    state: int,
    parameters: Mapping[str, object] | None = None,
    trans_choice_number: object = None,
) -> dict[str, object]:
    return {
        "locale": "en",
        "fallback_locale": fallback_locale,
        "domain": "messages",
        "id": id,
        "translation": translation,
        "parameters": dict(parameters or {}),
        "state": state,
        "trans_choice_number": trans_choice_number,
    }


def test_every_message_is_collected_with_its_state() -> None:
    inner = _translator()
    inner.set_fallback_locales(["fr", "ru"])
    collector = DataCollectorTranslator(inner)

    _ = collector.trans("foo")
    _ = collector.trans("bar")
    _ = collector.trans("choice", {"%count%": 0})
    _ = collector.trans("bar_ru")
    _ = collector.trans("bar_ru", {"foo": "bar"})

    assert collector.get_collected_messages() == [
        _message(
            id="foo",
            translation="foo (en)",
            fallback_locale=None,
            state=DataCollectorTranslator.MESSAGE_DEFINED,
        ),
        _message(
            id="bar",
            translation="bar (fr)",
            fallback_locale="fr",
            state=DataCollectorTranslator.MESSAGE_EQUALS_FALLBACK,
        ),
        _message(
            id="choice",
            translation="choice",
            fallback_locale=None,
            state=DataCollectorTranslator.MESSAGE_MISSING,
            parameters={"%count%": 0},
            trans_choice_number=0,
        ),
        _message(
            id="bar_ru",
            translation="bar (ru)",
            fallback_locale="ru",
            state=DataCollectorTranslator.MESSAGE_EQUALS_FALLBACK,
        ),
        _message(
            id="bar_ru",
            translation="bar (ru)",
            fallback_locale="ru",
            state=DataCollectorTranslator.MESSAGE_EQUALS_FALLBACK,
            parameters={"foo": "bar"},
        ),
    ]


def test_the_states_keep_their_values() -> None:
    assert (
        DataCollectorTranslator.MESSAGE_DEFINED,
        DataCollectorTranslator.MESSAGE_MISSING,
        DataCollectorTranslator.MESSAGE_EQUALS_FALLBACK,
    ) == (0, 1, 2)


def test_a_record_goes_to_on_collect_instead_of_the_own_list() -> None:
    received: list[dict[str, object]] = []
    collector = DataCollectorTranslator(_translator(), on_collect=received.append)

    _ = collector.trans("foo")

    assert [record["id"] for record in received] == ["foo"]
    assert collector.get_collected_messages() == []


@pytest.mark.parametrize(
    ("count", "expected"),
    [(3, 3), (2.5, 2.5), ("4", "4"), (" 4", None), ("four", None), (True, None), (None, None)],
)
def test_only_a_numeric_count_is_kept_as_the_choice_number(count: object, expected: object) -> None:
    collector = DataCollectorTranslator(_translator())

    _ = collector.trans("missing", {"%count%": count})

    assert collector.get_collected_messages()[0]["trans_choice_number"] == expected


def test_the_global_parameters_are_the_wrapped_translators() -> None:
    translatable = TranslatableMessage("url.front")
    translator = Translator("en")
    translator.add_global_parameter("app", "My app")
    translator.add_global_parameter("url", translatable)

    collector = DataCollectorTranslator(translator)

    assert collector.get_global_parameters() == {"app": "My app", "url": translatable}


def test_a_wrapped_translator_without_globals_or_fallbacks_has_none() -> None:
    collector = DataCollectorTranslator(_Bag())

    assert collector.get_global_parameters() == {}
    assert collector.get_fallback_locales() == []


def test_the_fallback_locales_are_the_wrapped_translators() -> None:
    inner = _translator()
    inner.set_fallback_locales(["fr"])

    assert DataCollectorTranslator(inner).get_fallback_locales() == ["fr"]


@pytest.mark.anyio
async def test_reset_forgets_what_was_collected() -> None:
    collector = DataCollectorTranslator(_translator())
    _ = collector.trans("foo")

    await collector.reset()

    assert collector.get_collected_messages() == []


def test_warming_up_delegates_to_the_wrapped_translator(tmp_path: Path) -> None:
    resource = tmp_path / "messages.en.json"
    _ = resource.write_text('{"foo": "bar"}', encoding="utf-8")
    inner = Translator("en")
    inner.add_loader("json", JsonFileLoader())
    inner.add_resource("json", resource, "en")
    collector = DataCollectorTranslator(inner)

    written = collector.warm_up(tmp_path / "cache")

    assert len(written) == 1
    assert written[0].startswith(str(tmp_path / "cache" / "catalogue.en."))


def test_warming_up_a_translator_with_nothing_to_warm_writes_nothing(tmp_path: Path) -> None:
    assert DataCollectorTranslator(_Bag()).warm_up(tmp_path) == []


def test_locale_and_catalogues_are_the_wrapped_translators() -> None:
    inner = _translator()
    collector = DataCollectorTranslator(inner)

    collector.set_locale("fr")

    assert collector.get_locale() == inner.get_locale() == "fr"
    assert collector.get_catalogue() is inner.get_catalogue()
    assert collector.get_catalogues() == inner.get_catalogues()


def test_it_is_a_resettable_locale_aware_translator_bag() -> None:
    collector = DataCollectorTranslator(_translator())

    assert isinstance(collector, TranslatorInterface)
    assert isinstance(collector, TranslatorBagInterface)
    assert isinstance(collector, LocaleAwareInterface)
    assert isinstance(collector, ResetInterface)


@final
class _Bag:
    """A wrapped translator with the three interfaces and nothing else."""

    def __init__(self) -> None:
        self._inner = IdentityTranslator()
        self._catalogue = MessageCatalogue("en")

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
        del locale
        return self._catalogue

    def get_catalogues(self) -> list[MessageCatalogueInterface]:
        return [self._catalogue]

"""The translator: loaders, fallbacks, the context-local locale and the catalogue cache."""

from __future__ import annotations

import asyncio
import contextvars
import json
import os
from typing import TYPE_CHECKING, final, override

import pytest

from tests.support.fixtures import FIXTURES
from xtr_translation.exception import (
    InvalidArgumentError,
    LogicError,
    NotFoundResourceError,
)
from xtr_translation.formatter import IntlFormatterInterface, MessageFormatter
from xtr_translation.loader import (
    ArrayLoader,
    CsvFileLoader,
    IniFileLoader,
    JsonFileLoader,
    LoaderInterface,
)
from xtr_translation.translator import Translator

if TYPE_CHECKING:
    from collections.abc import Mapping
    from pathlib import Path

    from xtr_translation_contracts import TranslatorInterface

    from xtr_translation.message_catalogue import MessageCatalogue

INVALID_LOCALES = [
    "fr FR",
    "français",
    "fr+en",
    "utf#8",
    "fr&en",
    "fr~FR",
    " fr",
    "fr ",
    "fr*",
    "fr/FR",
    "fr\\FR",
]

VALID_LOCALES = [
    "",
    "fr",
    "francais",
    "FR",
    "frFR",
    "fr-FR",
    "fr_FR",
    "fr.FR",
    "fr-FR.UTF8",
    "sr@latin",
]


@final
class _Translatable:
    """A message that translates itself through whatever translator renders it."""

    def __init__(
        self,
        message: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
    ) -> None:
        self._message = message
        self._parameters = parameters
        self._domain = domain

    def trans(self, translator: TranslatorInterface, locale: str | None = None) -> str:
        return translator.trans(self._message, self._parameters, self._domain, locale)


@final
class _RecordingLoader(LoaderInterface):
    """Delegates to the JSON loader, recording every resource it was handed."""

    def __init__(self) -> None:
        self.loaded: list[object] = []

    @override
    def load(self, resource: object, locale: str, domain: str = "messages") -> MessageCatalogue:
        self.loaded.append(resource)
        return JsonFileLoader().load(resource, locale, domain)


@final
class _FailingLoader(LoaderInterface):
    """Fails the test when the cache should have answered instead."""

    @override
    def load(self, resource: object, locale: str, domain: str = "messages") -> MessageCatalogue:
        raise AssertionError("The cache should have answered; no loader may run.")


@final
class _RecordingIntlFormatter(IntlFormatterInterface):
    """Returns the message untouched, recording every call."""

    def __init__(self) -> None:
        self.calls: list[tuple[str, str]] = []

    @override
    def format_intl(
        self, message: str, locale: str, parameters: Mapping[str, object] | None = None
    ) -> str:
        self.calls.append((message, locale))
        return message


def _write_messages(path: Path, messages: Mapping[str, object]) -> None:
    _ = path.write_text(json.dumps(messages), encoding="utf-8")


def _age(path: Path, nanoseconds: int) -> None:
    """Move ``path``'s modification time back, so a rewrite visibly changes it."""
    status = path.stat()
    os.utime(path, ns=(status.st_atime_ns, status.st_mtime_ns - nanoseconds))


@pytest.mark.parametrize("locale", INVALID_LOCALES)
def test_the_constructor_refuses_an_invalid_locale(locale: str) -> None:
    with pytest.raises(InvalidArgumentError):
        _ = Translator(locale)


@pytest.mark.parametrize("locale", VALID_LOCALES)
def test_the_constructor_accepts_a_valid_locale(locale: str) -> None:
    translator = Translator(locale)

    assert translator.get_locale() == (locale or "en")


def test_the_locale_is_read_back_as_set() -> None:
    translator = Translator("en")

    assert translator.get_locale() == "en"
    translator.set_locale("fr")
    assert translator.get_locale() == "fr"


@pytest.mark.parametrize("locale", INVALID_LOCALES)
def test_set_locale_refuses_an_invalid_locale(locale: str) -> None:
    translator = Translator("fr")

    with pytest.raises(InvalidArgumentError):
        translator.set_locale(locale)


@pytest.mark.parametrize("locale", VALID_LOCALES)
def test_set_locale_accepts_a_valid_locale(locale: str) -> None:
    translator = Translator(locale)

    translator.set_locale(locale)

    assert translator.get_locale() == (locale or "en")


def test_get_catalogue_answers_an_empty_catalogue_per_locale() -> None:
    translator = Translator("en")

    assert translator.get_catalogue().get_locale() == "en"
    assert translator.get_catalogue().all() == {}

    translator.set_locale("fr")
    assert translator.get_catalogue("fr").get_locale() == "fr"


def test_get_catalogue_consolidates_every_loader_and_domain() -> None:
    translator = Translator("whatever")
    translator.add_loader("loader-a", ArrayLoader())
    translator.add_loader("loader-b", ArrayLoader())
    translator.add_resource("loader-a", {"foo": "foofoo"}, "whatever", "domain-a")
    translator.add_resource("loader-b", {"bar": "foobar"}, "whatever", "domain-b")

    catalogue = translator.get_catalogue("whatever")

    assert catalogue.defines("foo", "domain-a")
    assert catalogue.defines("bar", "domain-b")


def test_set_fallback_locales_applies_to_already_loaded_catalogues() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foofoo"}, "en")
    translator.add_resource("array", {"bar": "foobar"}, "fr")
    assert translator.trans("bar") == "bar"

    translator.set_fallback_locales(["fr"])

    assert translator.trans("bar") == "foobar"
    assert translator.get_fallback_locales() == ["fr"]


def test_set_fallback_locales_walks_every_fallback() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foo (en)"}, "en")
    translator.add_resource("array", {"bar": "bar (fr)"}, "fr")
    _ = translator.trans("bar")

    translator.set_fallback_locales(["fr_FR", "fr"])

    assert translator.trans("bar") == "bar (fr)"


@pytest.mark.parametrize("locale", INVALID_LOCALES)
def test_set_fallback_locales_refuses_an_invalid_locale(locale: str) -> None:
    translator = Translator("fr")

    with pytest.raises(InvalidArgumentError):
        translator.set_fallback_locales(["fr", locale])


@pytest.mark.parametrize("locale", VALID_LOCALES)
def test_set_fallback_locales_accepts_a_valid_locale(locale: str) -> None:
    translator = Translator(locale)

    translator.set_fallback_locales(["fr", locale])

    assert translator.get_fallback_locales() == ["fr", locale]


def test_trans_falls_back_to_the_configured_locale() -> None:
    translator = Translator("fr_FR")
    translator.set_fallback_locales(["en"])
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"bar": "foobar"}, "en")

    assert translator.trans("bar") == "foobar"


@pytest.mark.parametrize("locale", INVALID_LOCALES)
def test_add_resource_refuses_an_invalid_locale(locale: str) -> None:
    translator = Translator("fr")

    with pytest.raises(InvalidArgumentError):
        translator.add_resource("array", {"foo": "foofoo"}, locale)


@pytest.mark.parametrize("locale", VALID_LOCALES)
def test_add_resource_accepts_a_valid_locale(locale: str) -> None:
    translator = Translator("fr")

    translator.add_resource("array", {"foo": "foofoo"}, locale)


def test_a_resource_added_after_trans_is_picked_up() -> None:
    translator = Translator("fr")
    translator.add_loader("array", ArrayLoader())
    translator.set_fallback_locales(["en"])

    translator.add_resource("array", {"foo": "foofoo"}, "en")
    assert translator.trans("foo") == "foofoo"

    translator.add_resource("array", {"bar": "foobar"}, "en")
    assert translator.trans("bar") == "foobar"


@pytest.mark.parametrize(
    ("extension", "loader"),
    [
        ("csv", CsvFileLoader()),
        ("ini", IniFileLoader()),
        ("json", JsonFileLoader()),
    ],
)
def test_a_missing_file_raises_when_there_is_no_fallback(
    extension: str, loader: LoaderInterface
) -> None:
    translator = Translator("en")
    translator.add_loader(extension, loader)
    translator.add_resource(extension, FIXTURES / "non-existing", "en")
    translator.add_resource(extension, FIXTURES / f"resources.{extension}", "en")

    with pytest.raises(NotFoundResourceError):
        _ = translator.trans("foo")


@pytest.mark.parametrize(
    ("extension", "loader"),
    [
        ("csv", CsvFileLoader()),
        ("ini", IniFileLoader()),
        ("json", JsonFileLoader()),
    ],
)
def test_a_missing_file_is_skipped_when_a_fallback_answers(
    extension: str, loader: LoaderInterface
) -> None:
    translator = Translator("en_GB")
    translator.add_loader(extension, loader)
    translator.add_resource(extension, FIXTURES / "non-existing", "en_GB")
    translator.add_resource(extension, FIXTURES / f"resources.{extension}", "en", "resources")

    assert translator.trans("foo", None, "resources") == "bar"


def test_trans_walks_the_cldr_parent_chain() -> None:
    translator = Translator("en_GB")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foofoo"}, "en_GB")
    translator.add_resource("array", {"bar": "foobar"}, "en_001")
    translator.add_resource("array", {"baz": "foobaz"}, "en")

    assert translator.trans("foo") == "foofoo"
    assert translator.trans("bar") == "foobar"
    assert translator.trans("baz") == "foobaz"


def test_trans_walks_parents_before_the_configured_fallbacks() -> None:
    translator = Translator("en_GB_scouse")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foofoo"}, "en_GB_scouse")
    translator.add_resource("array", {"bar": "foobar"}, "en_GB")
    translator.add_resource("array", {"baz": "foobaz"}, "en_001")
    translator.add_resource("array", {"bar": "en", "qux": "fooqux"}, "en")
    translator.add_resource("array", {"bar": "nl_NL", "fallback": "nl_NL"}, "nl_NL")
    translator.add_resource("array", {"bar": "nl", "fallback": "nl"}, "nl")
    translator.set_fallback_locales(["nl_NL", "nl"])

    assert translator.trans("foo") == "foofoo"
    assert translator.trans("bar") == "foobar"
    assert translator.trans("baz") == "foobaz"
    assert translator.trans("qux") == "fooqux"
    assert translator.trans("fallback") == "nl_NL"


def test_a_language_in_an_unusual_script_falls_back_no_further() -> None:
    translator = Translator("az_Cyrl")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foofoo"}, "az_Cyrl")
    translator.add_resource("array", {"bar": "foobar"}, "az")

    assert translator.trans("foo") == "foofoo"
    assert translator.trans("bar") == "bar"


@pytest.mark.parametrize(
    ("expected_locale", "locale"),
    [
        ("en", "en_US"),
        ("en", "en-US"),
        ("sl_Latn_IT", "sl_Latn_IT_nedis"),
        ("sl_Latn", "sl_Latn_IT"),
        ("sl-Latn-IT", "sl-Latn-IT-nedis"),
        ("sl-Latn", "sl-Latn-IT"),
    ],
)
def test_trans_falls_back_to_the_locale_without_its_last_subtag(
    expected_locale: str, locale: str
) -> None:
    translator = Translator(locale)
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foofoo"}, locale)
    translator.add_resource("array", {"bar": "foobar"}, expected_locale)

    assert translator.trans("bar") == "foobar"


def test_each_configured_fallback_is_tried_in_order() -> None:
    translator = Translator("fr_FR")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foo (en_US)"}, "en_US")
    translator.add_resource("array", {"foo": "foo (en)", "bar": "bar (en)"}, "en")
    translator.set_fallback_locales(["en_US", "en"])

    assert translator.trans("foo") == "foo (en_US)"
    assert translator.trans("bar") == "bar (en)"


def test_a_message_nowhere_defined_comes_back_as_its_id() -> None:
    translator = Translator("fr")
    translator.set_fallback_locales(["en"])
    translator.add_loader("array", ArrayLoader())

    assert translator.trans("non-existent") == "non-existent"


def test_a_resource_without_a_registered_loader_is_refused() -> None:
    translator = Translator("en")
    translator.add_resource("array", {"foo": "foofoo"}, "en")

    with pytest.raises(LogicError, match='No loader is registered for the "array" format'):
        _ = translator.trans("foo")


def test_the_refusal_names_a_file_resource() -> None:
    translator = Translator("en")
    translator.add_resource("missing", "messages.en.missing", "en")

    with pytest.raises(
        LogicError,
        match=(
            r'No loader is registered for the "missing" format'
            r' when loading the "messages\.en\.missing" resource'
        ),
    ):
        _ = translator.get_catalogue("en")


def test_every_fallback_catalogue_is_chained() -> None:
    translator = Translator("fr")
    translator.set_fallback_locales(["ru", "en"])

    _ = translator.get_catalogue("fr")

    assert translator.get_catalogue("ru").get_fallback_catalogue() is not None


def test_fallback_catalogues_keep_their_resources(tmp_path: Path) -> None:
    empty = tmp_path / "empty.json"
    _write_messages(empty, {})
    resources = tmp_path / "resources.json"
    _write_messages(resources, {"foo": "bar"})
    translator = Translator("en_GB")
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", empty, "en_GB")
    translator.add_resource("json", resources, "en")

    assert translator.trans("foo") == "bar"
    assert translator.get_catalogue("en").get_resources() == [resources.resolve()]
    assert sorted(translator.get_catalogue("en_GB").get_resources()) == sorted(
        [empty.resolve(), resources.resolve()]
    )


@pytest.mark.parametrize(
    ("expected", "message_id", "translation", "parameters"),
    [
        ("The library is great!", "The lib is great!", "The library is great!", None),
        (
            "The library is awesome!",
            "The lib is %what%!",
            "The library is %what%!",
            {"%what%": "awesome"},
        ),
    ],
)
def test_trans_writes_the_parameters_into_the_translation(
    expected: str,
    message_id: str,
    translation: str,
    parameters: Mapping[str, object] | None,
) -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {message_id: translation}, "fr", "")

    assert translator.trans(message_id, parameters, "", "fr") == expected


def test_a_translatable_parameter_is_translated_first() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"The lib is %what%!": "The library is %what%!"}, "fr", "")
    parameter = _Translatable("The lib is %what%!", {"%what%": "awesome"}, "")

    assert (
        translator.trans("The lib is %what%!", {"%what%": parameter}, "", "fr")
        == "The library is The library is awesome!!"
    )


@pytest.mark.parametrize(
    ("number", "expected"),
    [(0, "There are no apples"), (1, "There is one apple"), (3, "There are 3 apples")],
)
def test_trans_formats_an_icu_domain_with_icu_rules(number: int, expected: str) -> None:
    pattern = (
        "{apples, plural, =0 {There are no apples} one {There is one apple}"
        " other {There are # apples}}"
    )
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {pattern: pattern}, "en", "test+intl-icu")

    assert translator.trans(pattern, {"{apples}": number}, "test+intl-icu", "en") == expected


@pytest.mark.parametrize("locale", INVALID_LOCALES)
def test_trans_refuses_an_invalid_locale(locale: str) -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foofoo"}, "en")

    with pytest.raises(InvalidArgumentError):
        _ = translator.trans("foo", None, "", locale)


@pytest.mark.parametrize("locale", VALID_LOCALES)
def test_trans_accepts_a_valid_locale(locale: str) -> None:
    translator = Translator(locale)
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"test": "OK"}, locale)

    assert translator.trans("test") == "OK"
    assert translator.trans("test", None, None, locale) == "OK"


def test_nested_messages_are_reached_by_their_dotted_ids() -> None:
    messages = {
        "dotted": {"is": {"great": "The library is great!"}},
        "foo": {"bar": {"baz": "Foo Bar Baz"}, "baz": "Foo Baz"},
    }
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", messages, "fr", "")

    assert translator.trans("dotted.is.great", None, "", "fr") == "The library is great!"
    assert translator.trans("foo.bar.baz", None, "", "fr") == "Foo Bar Baz"
    assert translator.trans("foo.baz", None, "", "fr") == "Foo Baz"


def test_an_empty_id_translates_to_nothing_without_loading() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "foofoo"}, "en")

    assert translator.trans("") == ""
    assert translator._catalogues == {}


def test_an_icu_domain_resource_wins_over_the_plain_one() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())

    translator.add_resource("array", {"some_message": "Hello %name%"}, "en")
    assert translator.trans("some_message", {"%name%": "Bob"}) == "Hello Bob"

    translator.add_resource("array", {"some_message": "Hi {name}"}, "en", "messages+intl-icu")
    assert translator.trans("some_message", {"%name%": "Bob"}) == "Hi Bob"


def test_the_last_added_resource_decides_the_formatter() -> None:
    intl_formatter = _RecordingIntlFormatter()
    translator = Translator("en", MessageFormatter(None, intl_formatter))
    translator.add_loader("array", ArrayLoader())

    translator.add_resource("array", {"some_message": "hello intl"}, "en", "messages+intl-icu")
    translator.add_resource("array", {"some_message": "hello"}, "en", "messages")
    assert translator.trans("some_message", None, "messages") == "hello"
    assert intl_formatter.calls == []

    translator.add_resource("array", {"some_message": "hello intl"}, "en", "messages+intl-icu")
    assert translator.trans("some_message", None, "messages") == "hello intl"
    assert intl_formatter.calls == [("hello intl", "en")]


def test_a_global_parameter_fills_every_message() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"welcome": "Welcome {name}!"}, "en")
    translator.add_resource("array", {"welcome": "Bienvenue {name}!"}, "fr")

    translator.add_global_parameter("{name}", "Global name")

    assert translator.trans("welcome") == "Welcome Global name!"
    assert translator.trans("welcome", None, None, "fr") == "Bienvenue Global name!"
    assert translator.trans("welcome", {"{name}": "John"}) == "Welcome John!"
    assert translator.trans("welcome", {"{name}": "Jean"}, None, "fr") == "Bienvenue Jean!"
    assert translator.get_global_parameters() == {"{name}": "Global name"}


def test_a_global_translatable_parameter_is_translated_in_the_message_locale() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"welcome": "Welcome on {link}!"}, "en")
    translator.add_resource("array", {"welcome": "Bienvenue sur {link}!"}, "fr")
    translator.add_resource("array", {"url": "example.com/admin"}, "en", "globals")
    translator.add_resource("array", {"url": "example.fr/admin"}, "fr", "globals")

    translator.add_global_parameter("{link}", _Translatable("url", None, "globals"))

    assert translator.trans("welcome") == "Welcome on example.com/admin!"
    assert translator.trans("welcome", None, None, "fr") == "Bienvenue sur example.fr/admin!"
    assert translator.trans("welcome", {"{link}": "other.com"}) == "Welcome on other.com!"
    assert translator.trans("welcome", {"{link}": "autre.fr"}, None, "fr") == (
        "Bienvenue sur autre.fr!"
    )


def test_a_global_parameter_reaches_icu_domains_too() -> None:
    domain = "test.+intl-icu"
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource(
        "array",
        {
            "apples": (
                "{apples, plural, =0 {There are no apples} one {There is one apple}"
                " other {There are # apples}}"
            )
        },
        "en",
        domain,
    )

    translator.add_global_parameter("{apples}", 42)

    assert translator.trans("apples", None, domain) == "There are 42 apples"
    assert translator.trans("apples", {"{apples}": 1}, domain) == "There is one apple"


@pytest.mark.anyio
async def test_two_tasks_each_see_their_own_locale() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"greeting": "Hello"}, "en")
    translator.add_resource("array", {"greeting": "Bonjour"}, "fr")
    translator.add_resource("array", {"greeting": "Hallo"}, "de")
    seen: dict[str, tuple[str, str]] = {}

    async def translate_in(locale: str) -> None:
        translator.set_locale(locale)
        await asyncio.sleep(0)
        seen[locale] = (translator.get_locale(), translator.trans("greeting"))

    async with asyncio.TaskGroup() as tasks:
        _ = tasks.create_task(translate_in("fr"))
        _ = tasks.create_task(translate_in("de"))

    assert seen == {"fr": ("fr", "Bonjour"), "de": ("de", "Hallo")}
    assert translator.get_locale() == "en"


def test_the_locale_variable_is_declared_for_detachment() -> None:
    translator = Translator("en")

    variable, fresh_value = translator.detached_variable

    assert variable is translator._locale
    assert fresh_value is None


def test_a_unit_of_work_begins_at_the_default_locale_and_ends_where_it_was() -> None:
    translator = Translator("en")
    translator.set_locale("fr")

    token = translator.unit_began()

    assert translator.get_locale() == "en"
    translator.set_locale("de")
    translator.unit_ended(token)
    assert translator.get_locale() == "fr"


def test_a_unit_ended_in_another_context_is_quietly_skipped() -> None:
    translator = Translator("en")

    token = contextvars.copy_context().run(translator.unit_began)
    translator.unit_ended(token)

    assert translator.get_locale() == "en"


@pytest.mark.parametrize("debug", [True, False])
def test_a_fresh_cache_answers_without_the_loader(tmp_path: Path, debug: bool) -> None:
    resource = tmp_path / "messages.any_locale.json"
    _write_messages(resource, {"test": "OK"})
    intl_resource = tmp_path / "intl.any_locale.json"
    _write_messages(intl_resource, {"test+intl": "OK"})
    cache_dir = tmp_path / "cache"

    translator = Translator("any_locale", cache_dir=cache_dir, debug=debug)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "any_locale")
    translator.add_resource("json", intl_resource, "any_locale", "messages+intl-icu")
    assert translator.trans("test") == "OK"
    assert translator.trans("test+intl", None, "messages+intl-icu") == "OK"

    translator = Translator("any_locale", cache_dir=cache_dir, debug=debug)
    translator.add_loader("json", _FailingLoader())
    translator.add_resource("json", resource, "any_locale")
    translator.add_resource("json", intl_resource, "any_locale", "messages+intl-icu")
    assert translator.trans("test") == "OK"
    assert translator.trans("test+intl", None, "messages+intl-icu") == "OK"


def test_a_debug_cache_is_rebuilt_when_a_resource_changes(tmp_path: Path) -> None:
    resource = tmp_path / "messages.fr.json"
    _write_messages(resource, {"test": "OLD"})
    _age(resource, 10_000_000_000)
    cache_dir = tmp_path / "cache"

    translator = Translator("fr", cache_dir=cache_dir, debug=True)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OLD"

    _write_messages(resource, {"test": "NEW"})
    loader = _RecordingLoader()
    translator = Translator("fr", cache_dir=cache_dir, debug=True)
    translator.add_loader("json", loader)
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "NEW"
    assert loader.loaded == [resource]


def test_a_production_cache_is_trusted_even_when_a_resource_changes(tmp_path: Path) -> None:
    resource = tmp_path / "messages.fr.json"
    _write_messages(resource, {"test": "OLD"})
    _age(resource, 10_000_000_000)
    cache_dir = tmp_path / "cache"

    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OLD"

    _write_messages(resource, {"test": "NEW"})
    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", _FailingLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OLD"


def test_a_debug_cache_is_stale_when_a_resource_vanishes(tmp_path: Path) -> None:
    resource = tmp_path / "messages.fr.json"
    _write_messages(resource, {"test": "OK"})
    cache_dir = tmp_path / "cache"

    translator = Translator("fr", cache_dir=cache_dir, debug=True)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OK"

    resource.unlink()
    translator = Translator("fr", cache_dir=cache_dir, debug=True)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "fr")
    with pytest.raises(NotFoundResourceError):
        _ = translator.trans("test")


def test_a_production_cache_is_trusted_when_a_resource_vanishes(tmp_path: Path) -> None:
    resource = tmp_path / "messages.fr.json"
    _write_messages(resource, {"test": "OK"})
    cache_dir = tmp_path / "cache"

    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OK"

    resource.unlink()
    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", _FailingLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OK"


def test_translators_sharing_a_cache_directory_leave_each_others_cache_usable(
    tmp_path: Path,
) -> None:
    resource = tmp_path / "messages.fr.json"
    _write_messages(resource, {"test": "OK"})
    other_resource = tmp_path / "other.fr.json"
    _write_messages(other_resource, {"test": "OTHER"})
    cache_dir = tmp_path / "cache"

    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OK"

    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", other_resource, "fr")
    _ = translator.trans("test")

    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", _FailingLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OK"


def test_only_the_requested_locale_gets_a_cache_file(tmp_path: Path) -> None:
    resource = tmp_path / "messages.a.json"
    _write_messages(resource, {"foo": "foo (a)"})
    cache_dir = tmp_path / "cache"
    translator = Translator("a", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "a")
    translator.set_fallback_locales(["b"])

    _ = translator.trans("bar")

    assert len(list(cache_dir.glob("catalogue.*.json"))) == 1


def test_a_locale_without_resources_of_its_own_gets_no_cache_file(tmp_path: Path) -> None:
    resource = tmp_path / "messages.en.json"
    _write_messages(resource, {"foo": "Foo"})
    cache_dir = tmp_path / "cache"
    translator = Translator("en", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "en")
    translator.set_fallback_locales(["en"])

    for locale in ("zz_1", "zz_2", "zz_3"):
        assert translator.trans("foo", locale=locale) == "Foo"

    assert list(cache_dir.glob("catalogue.*.json")) == []


def test_locales_backed_by_nothing_are_not_kept() -> None:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"foo": "Foo"}, "en")
    translator.add_global_parameter("%site%", "Bookshop")
    translator.set_fallback_locales(["en"])

    for index in range(50):
        assert translator.trans("foo", locale=f"zz{index}_x") == "Foo"
        assert translator.trans("missing %site%", locale=f"yy{index}") == "missing Bookshop"

    assert {catalogue.get_locale() for catalogue in translator.get_catalogues()} == {"en"}
    assert set(translator._global_translated) <= {"en"}


def test_a_cache_file_is_readable_by_others_and_an_unwritable_cache_is_skipped(
    tmp_path: Path,
) -> None:
    resource = tmp_path / "messages.en.json"
    _write_messages(resource, {"foo": "Foo"})
    cache_dir = tmp_path / "cache"
    translator = Translator("en", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "en")
    _ = translator.trans("foo")
    (written,) = cache_dir.glob("catalogue.*.json")

    blocked = tmp_path / "blocked"
    _ = blocked.write_text("a file where the cache directory should be", encoding="utf-8")
    unwritable = Translator("en", cache_dir=blocked / "cache")
    unwritable.add_loader("json", JsonFileLoader())
    unwritable.add_resource("json", resource, "en")

    assert written.stat().st_mode & 0o044 == 0o044
    assert unwritable.trans("foo") == "Foo"


def test_each_set_of_fallback_locales_gets_its_own_cache_file(tmp_path: Path) -> None:
    resource_a = tmp_path / "messages.a.json"
    _write_messages(resource_a, {"foo": "foo (a)"})
    resource_b = tmp_path / "messages.b.json"
    _write_messages(resource_b, {"bar": "bar (b)"})
    cache_dir = tmp_path / "cache"

    translator = Translator("a", cache_dir=cache_dir)
    translator.set_fallback_locales(["b"])
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource_a, "a")
    translator.add_resource("json", resource_b, "b")
    assert translator.trans("bar") == "bar (b)"

    translator.set_fallback_locales([])
    assert translator.trans("bar") == "bar"

    translator = Translator("a", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource_a, "a")
    translator.add_resource("json", resource_b, "b")
    assert translator.trans("bar") == "bar"


def test_primary_and_fallback_catalogues_hold_the_same_messages_cached_or_not(
    tmp_path: Path,
) -> None:
    resource_a = tmp_path / "messages.a.json"
    _write_messages(resource_a, {"foo": "foo (a)"})
    resource_b = tmp_path / "messages.b.json"
    _write_messages(resource_b, {"foo": "foo (b)", "bar": "bar (b)"})
    intl_resource_b = tmp_path / "intl.b.json"
    _write_messages(intl_resource_b, {"baz": "baz (b)"})
    cache_dir = tmp_path / "cache"

    for _round in ("builds the cache", "reads the cache"):
        translator = Translator("a", cache_dir=cache_dir)
        translator.set_fallback_locales(["b"])
        translator.add_loader("json", JsonFileLoader())
        translator.add_resource("json", resource_a, "a")
        translator.add_resource("json", resource_b, "b")
        translator.add_resource("json", intl_resource_b, "b", "messages+intl-icu")

        catalogue = translator.get_catalogue("a")
        assert not catalogue.defines("bar")

        fallback = catalogue.get_fallback_catalogue()
        assert fallback is not None
        assert fallback.defines("foo")
        assert fallback.defines("baz", "messages+intl-icu")


def test_a_cache_vary_change_uses_another_cache_file(tmp_path: Path) -> None:
    resource = tmp_path / "messages.a.json"
    _write_messages(resource, {"foo": "bar"})
    _age(resource, 10_000_000_000)
    cache_dir = tmp_path / "cache"

    translator = Translator("a", cache_dir=cache_dir, cache_vary={"scope": "one"})
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "a")
    assert translator.trans("foo", None, "messages", "a") == "bar"

    _write_messages(resource, {"foo": "ccc"})
    translator = Translator("a", cache_dir=cache_dir, cache_vary={"scope": "two"})
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "a")
    assert translator.trans("foo", None, "messages", "a") == "ccc"

    translator = Translator("a", cache_dir=cache_dir, cache_vary={"scope": "one"})
    translator.add_loader("json", _FailingLoader())
    translator.add_resource("json", resource, "a")
    assert translator.trans("foo", None, "messages", "a") == "bar"


@pytest.mark.parametrize(
    "contents",
    [
        "{",
        "[]",
        '{"messages": 42}',
        '{"locale": "other", "messages": {}, "fallbacks": [], "resources": {}}',
        '{"locale": "fr", "messages": {"messages": {"test": 1}}, "fallbacks": [], "resources": {}}',
        '{"locale": "fr", "messages": {}, "fallbacks": [{"locale": "fr"}], "resources": {}}',
    ],
)
def test_a_damaged_cache_file_is_rebuilt_not_crashed_on(tmp_path: Path, contents: str) -> None:
    resource = tmp_path / "messages.fr.json"
    _write_messages(resource, {"test": "OK"})
    cache_dir = tmp_path / "cache"

    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", JsonFileLoader())
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OK"

    (cache_file,) = cache_dir.glob("catalogue.fr.*.json")
    _ = cache_file.write_text(contents, encoding="utf-8")
    loader = _RecordingLoader()
    translator = Translator("fr", cache_dir=cache_dir)
    translator.add_loader("json", loader)
    translator.add_resource("json", resource, "fr")
    assert translator.trans("test") == "OK"
    assert loader.loaded == [resource]
    assert json.loads(cache_file.read_text(encoding="utf-8"))["locale"] == "fr"


def test_messages_read_from_memory_are_never_cached(tmp_path: Path) -> None:
    translator = Translator("fr", cache_dir=tmp_path)
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"test": "OK"}, "fr")

    assert translator.trans("test") == "OK"
    assert list(tmp_path.glob("catalogue.*.json")) == []


def test_a_fallback_read_from_memory_keeps_the_chain_out_of_the_cache(tmp_path: Path) -> None:
    resource = tmp_path / "messages.fr.json"
    _write_messages(resource, {"test": "OK"})
    cache_dir = tmp_path / "cache"

    translator = Translator("fr", cache_dir=cache_dir)
    translator.set_fallback_locales(["en"])
    translator.add_loader("json", JsonFileLoader())
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("json", resource, "fr")
    translator.add_resource("array", {"only": "en"}, "en")

    assert translator.trans("only") == "en"
    assert list(cache_dir.glob("catalogue.*.json")) == []


def test_resource_directories_are_scanned_lazily_and_later_directories_win(
    tmp_path: Path,
) -> None:
    first = tmp_path / "first"
    first.mkdir()
    _write_messages(first / "messages.fr.json", {"a": "first", "b": "first-b"})
    _write_messages(first / "security.de.json", {"denied": "Abgelehnt"})
    _ = (first / "README.md").write_text("not a catalogue", encoding="utf-8")
    _ = (first / "messages.fr.txt").write_text("other format", encoding="utf-8")
    second = tmp_path / "second"
    second.mkdir()
    _write_messages(second / "messages.fr.json", {"a": "second"})

    translator = Translator(
        "fr",
        resource_directories=(
            (first, ("json",)),
            (second, ("json",)),
            (tmp_path / "missing", ("json",)),
        ),
    )
    translator.add_loader("json", JsonFileLoader())

    assert translator.trans("a") == "second"
    assert translator.trans("b") == "first-b"
    assert translator.trans("denied", None, "security", "de") == "Abgelehnt"


def test_resource_directories_are_searched_as_the_reader_searches_them(tmp_path: Path) -> None:
    root = tmp_path / "translations"
    (root / "admin").mkdir(parents=True)
    (root / ".hidden").mkdir()
    outside = tmp_path / "outside"
    outside.mkdir()
    _write_messages(root / "admin" / "admin.fr.json", {"users": "Utilisateurs"})
    _write_messages(root / ".hidden" / "messages.fr.json", {"secret": "caché"})
    _write_messages(root / ".messages.fr.json", {"dot": "caché"})
    _write_messages(outside / "messages.fr.json", {"linked": "lié"})
    (root / "linked").symlink_to(outside, target_is_directory=True)

    translator = Translator("fr", resource_directories=((root, ("json",)),))
    translator.add_loader("json", JsonFileLoader())

    assert translator.trans("users", None, "admin") == "Utilisateurs"
    assert translator.trans("secret") == "secret"
    assert translator.trans("dot") == "dot"
    assert translator.trans("linked") == "linked"


def test_warm_up_writes_a_cache_file_per_locale(tmp_path: Path) -> None:
    directory = tmp_path / "translations"
    directory.mkdir()
    _write_messages(directory / "messages.fr.json", {"greeting": "Bonjour"})
    _write_messages(directory / "messages.en.json", {"greeting": "Hello"})
    warmed = tmp_path / "warmed"
    resource_directories = ((directory, ("json",)),)

    translator = Translator("fr", resource_directories=resource_directories)
    translator.add_loader("json", JsonFileLoader())
    written = translator.warm_up(warmed)

    assert sorted(written) == sorted(str(path) for path in warmed.glob("catalogue.*.json"))
    assert len(written) == 2

    translator = Translator("fr", cache_dir=warmed, resource_directories=resource_directories)
    translator.add_loader("json", _FailingLoader())
    assert translator.trans("greeting") == "Bonjour"
    assert translator.trans("greeting", None, None, "en") == "Hello"

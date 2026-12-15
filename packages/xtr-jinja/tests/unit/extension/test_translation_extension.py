from __future__ import annotations

from typing import TYPE_CHECKING, NoReturn

import jinja2
import pytest
from xtr_translation import ArrayLoader, TranslatableMessage, Translator

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import LogicError
from xtr_jinja.extension.trans_default_domain_tag import TransDefaultDomainTag
from xtr_jinja.extension.trans_tag import TRANS_ATTRIBUTE, TransTag
from xtr_jinja.extension.translation_extension import TranslationExtension

if TYPE_CHECKING:
    from pathlib import Path

pytestmark = pytest.mark.anyio


def _translator() -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"hello": "bonjour %name%"}, "fr")
    translator.add_resource("array", {"hello": "salut"}, "fr", "casual")
    translator.add_resource(
        "array", {"apples": "{0} no apple|{1} one apple|]1,Inf] %count% apples"}, "en"
    )
    return translator


def _extension() -> TranslationExtension:
    return TranslationExtension(_translator())


def test_a_message_is_translated_with_its_parameters() -> None:
    assert _extension().trans("hello", {"%name%": "Ana"}, locale="fr") == "bonjour Ana"


def test_a_message_is_read_from_the_domain_named() -> None:
    assert _extension().trans("hello", domain="casual", locale="fr") == "salut"


def test_a_count_picks_the_plural_form() -> None:
    assert _extension().trans("apples", count=3) == "3 apples"


def test_a_message_missing_from_its_domain_stays_as_written() -> None:
    assert _extension().trans("hello", domain="nowhere", locale="fr") == "hello"


def test_an_empty_message_translates_to_nothing() -> None:
    assert _extension().trans("") == ""


def test_no_message_translates_to_nothing() -> None:
    assert _extension().trans(None) == ""


def test_a_translatable_is_translated_into_the_locale_given_as_the_arguments() -> None:
    message = TranslatableMessage("hello", {"%name%": "Ana"})

    assert _extension().trans(message, "fr") == "bonjour Ana"


def test_a_translatable_is_translated_into_the_locale_named() -> None:
    message = TranslatableMessage("hello", domain="casual")

    assert _extension().trans(message, locale="fr") == "salut"


def test_an_empty_translatable_message_translates_to_nothing() -> None:
    assert _extension().trans(TranslatableMessage(""), locale="fr") == ""


def test_a_translatable_takes_no_parameters_of_its_own() -> None:
    with pytest.raises(LogicError, match="locale"):
        _ = _extension().trans(TranslatableMessage("hello"), {"%name%": "Ana"})


def test_a_text_message_takes_parameters_not_a_locale() -> None:
    with pytest.raises(LogicError, match="parameters"):
        _ = _extension().trans("hello", "fr")


def test_t_makes_a_message_to_translate_later() -> None:
    message = _extension().create_translatable("hello", {"%name%": "Ana"}, "casual")

    assert (message.get_message(), message.get_parameters(), message.get_domain()) == (
        "hello",
        {"%name%": "Ana"},
        "casual",
    )


def test_it_adds_the_trans_filter_and_the_t_function() -> None:
    extension = _extension()

    assert (list(extension.get_filters()), list(extension.get_functions())) == (["trans"], ["t"])


def test_it_adds_the_trans_tags() -> None:
    assert list(_extension().get_tags()) == [TransTag, TransDefaultDomainTag]


def test_the_tags_reach_its_filter_through_the_environment() -> None:
    extension = _extension()

    assert extension.get_environment_attributes() == {TRANS_ATTRIBUTE: extension.trans}


async def test_a_translated_message_is_escaped_in_an_escaped_template() -> None:
    environment = create_environment(
        EnvironmentOptions(), jinja2.DictLoader({}), [_extension()], {}
    )

    rendered = await environment.from_string(
        "{{ 'hello'|trans({'%name%': '<b>'}, locale='fr') }} "
        "{{ t('hello', domain='casual')|trans('fr') }}"
    ).render_async()

    assert rendered == "bonjour &lt;b&gt; salut"


# -- a message written as a constant ----------------------------------------------------------

_CONSTANT_MESSAGES = {
    "page.html.j2": "{{ 'greeting'|trans }}",
    "admin.html.j2": "{% trans_default_domain 'admin' %}{{ 'greeting'|trans }}",
}

_IN_FRENCH = [("page.html.j2", "Bonjour"), ("admin.html.j2", "Salut")]


def _greeting_translator() -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"greeting": "Hello"}, "en")
    translator.add_resource("array", {"greeting": "Bonjour"}, "fr")
    translator.add_resource("array", {"greeting": "Hi"}, "en", "admin")
    translator.add_resource("array", {"greeting": "Salut"}, "fr", "admin")
    return translator


def _translating(translator: Translator, options: EnvironmentOptions) -> jinja2.Environment:
    return create_environment(
        options, jinja2.DictLoader(_CONSTANT_MESSAGES), [TranslationExtension(translator)], {}
    )


def _compiles_nothing(*_arguments: object, **_options: object) -> NoReturn:
    message = "the template was compiled again instead of loaded from the cache"
    raise AssertionError(message)


@pytest.mark.parametrize("optimized", [True, False], ids=["optimized", "not_optimized"])
@pytest.mark.parametrize(("name", "expected"), _IN_FRENCH)
async def test_a_constant_message_is_translated_into_the_locale_it_renders_in(
    name: str, expected: str, optimized: bool
) -> None:
    translator = _greeting_translator()
    template = _translating(translator, EnvironmentOptions(optimized=optimized)).get_template(name)
    translator.set_locale("fr")

    assert await template.render_async() == expected


@pytest.mark.parametrize(("name", "expected"), _IN_FRENCH)
async def test_a_constant_message_from_the_compiled_cache_is_translated_into_the_render_locale(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch, name: str, expected: str
) -> None:
    options = EnvironmentOptions(cache_dir=str(tmp_path / "jinja"))
    _ = _translating(_greeting_translator(), options).get_template(name)
    translator = _greeting_translator()
    translator.set_locale("fr")
    cached = _translating(translator, options)
    monkeypatch.setattr(cached, "compile", _compiles_nothing)

    assert await cached.get_template(name).render_async() == expected

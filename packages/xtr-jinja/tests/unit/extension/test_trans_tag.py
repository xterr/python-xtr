from __future__ import annotations

from typing import TYPE_CHECKING, override

import jinja2
import pytest
from xtr_translation import ArrayLoader, StaticMessage, TranslatableMessage, Translator

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.exception import LogicError
from xtr_jinja.extension import AbstractExtension
from xtr_jinja.extension.trans_tag import TransTag
from xtr_jinja.extension.translation_extension import TranslationExtension

if TYPE_CHECKING:
    from collections.abc import Mapping

pytestmark = pytest.mark.anyio


def _translator() -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource(
        "array",
        {
            "Hello %name%": "Bonjour %name%",
            "<b>Hi</b> %name%": "<b>Salut</b> %name%",
            "%count% apples": "{0} aucune pomme|{1} une pomme|]1,Inf] %count% pommes",
        },
        "fr",
    )
    translator.add_resource("array", {"Hello %name%": "Salut %name%"}, "fr", "casual")
    return translator


def _environment(*, autoescape: bool = True) -> jinja2.Environment:
    return create_environment(
        EnvironmentOptions(autoescape=autoescape),
        jinja2.DictLoader({}),
        [TranslationExtension(_translator())],
        {},
    )


async def _render(
    source: str, context: Mapping[str, object] | None = None, *, autoescape: bool = True
) -> str:
    template = _environment(autoescape=autoescape).from_string(source)
    return await template.render_async(context or {})


async def test_a_message_is_translated_where_it_stands() -> None:
    rendered = await _render(
        "{% trans with {'%name%': 'Ana'} into 'fr' %}Hello %name%{% endtrans %}"
    )

    assert rendered == "Bonjour Ana"


async def test_a_placeholder_reads_the_variable_of_its_name() -> None:
    rendered = await _render("{% trans into 'fr' %}Hello %name%{% endtrans %}", {"name": "Ana"})

    assert rendered == "Bonjour Ana"


async def test_a_parameter_given_wins_over_the_variable() -> None:
    rendered = await _render(
        "{% trans with {'%name%': 'Bob'} into 'fr' %}Hello %name%{% endtrans %}", {"name": "Ana"}
    )

    assert rendered == "Bonjour Bob"


async def test_parameters_may_be_any_expression() -> None:
    rendered = await _render(
        "{% trans with greeted into 'fr' %}Hello %name%{% endtrans %}",
        {"greeted": {"%name%": "Ana"}},
    )

    assert rendered == "Bonjour Ana"


async def test_a_count_picks_the_plural_form() -> None:
    rendered = await _render("{% trans count 3 into 'fr' %}%count% apples{% endtrans %}")

    assert rendered == "3 pommes"


async def test_a_message_is_read_from_the_domain_named() -> None:
    rendered = await _render(
        "{% trans from 'casual' into 'fr' %}Hello %name%{% endtrans %}", {"name": "Ana"}
    )

    assert rendered == "Salut Ana"


async def test_the_message_is_trimmed_and_a_doubled_percent_is_one() -> None:
    rendered = await _render("{% trans %}\n  100%% sure\n{% endtrans %}")

    assert rendered == "100% sure"


async def test_an_empty_message_translates_to_nothing() -> None:
    assert await _render("[{% trans %}{% endtrans %}]") == "[]"


async def test_in_an_escaped_template_the_translation_is_markup_and_parameters_are_escaped() -> (
    None
):
    rendered = await _render(
        "{% trans into 'fr' %}<b>Hi</b> %name%{% endtrans %}", {"name": "<i>Ana</i>"}
    )

    assert rendered == "<b>Salut</b> &lt;i&gt;Ana&lt;/i&gt;"


async def test_in_an_unescaped_template_nothing_is_escaped() -> None:
    rendered = await _render(
        "{% trans into 'fr' %}<b>Hi</b> %name%{% endtrans %}",
        {"name": "<i>Ana</i>"},
        autoescape=False,
    )

    assert rendered == "<b>Salut</b> <i>Ana</i>"


async def _render_file(name: str, parameter: object) -> str:
    environment = create_environment(
        EnvironmentOptions(),
        jinja2.DictLoader(
            {name: "{% trans with {'%name%': p} into 'fr' %}Hello %name%{% endtrans %}"}
        ),
        [TranslationExtension(_translator())],
        {},
    )
    return await environment.get_template(name).render_async(p=parameter)


async def test_a_static_message_parameter_is_escaped_in_an_html_template() -> None:
    rendered = await _render_file("page.html.j2", StaticMessage("<script>"))

    assert rendered == "Bonjour &lt;script&gt;"


async def test_a_translatable_parameter_is_translated_then_escaped_in_an_html_template() -> None:
    parameter = TranslatableMessage("Hello %name%", {"%name%": "<b>"})

    rendered = await _render_file("page.html.j2", parameter)

    assert rendered == "Bonjour Bonjour &lt;b&gt;"


async def test_a_static_message_parameter_is_written_as_is_in_a_text_template() -> None:
    rendered = await _render_file("page.txt.j2", StaticMessage("<script>"))

    assert rendered == "Bonjour <script>"


async def test_a_translatable_parameter_is_translated_as_is_in_a_text_template() -> None:
    parameter = TranslatableMessage("Hello %name%", {"%name%": "<b>"})

    rendered = await _render_file("page.txt.j2", parameter)

    assert rendered == "Bonjour Bonjour <b>"


async def test_a_count_stays_a_number_in_an_escaped_template() -> None:
    rendered = await _render(
        "{% trans with {'%count%': n} into 'fr' %}%count% apples{% endtrans %}", {"n": 1}
    )

    assert rendered == "une pomme"


async def test_a_count_given_as_text_is_escaped_in_an_escaped_template() -> None:
    rendered = await _render("{% trans count n %}%count% apples{% endtrans %}", {"n": "<script>"})

    assert "<script>" not in rendered
    assert "&lt;script&gt;" in rendered


async def test_a_count_clause_still_picks_the_plural_form_in_an_escaped_template() -> None:
    rendered = await _render("{% trans count n into 'fr' %}%count% apples{% endtrans %}", {"n": 1})

    assert rendered == "une pomme"


def test_a_message_holding_a_variable_is_refused() -> None:
    with pytest.raises(jinja2.TemplateSyntaxError, match="simple text"):
        _ = _environment().from_string("{% trans %}Hello {{ name }}{% endtrans %}")


def test_an_unknown_keyword_is_refused() -> None:
    with pytest.raises(jinja2.TemplateSyntaxError, match='"into"'):
        _ = _environment().from_string("{% trans from 'a' count 3 %}x{% endtrans %}")


async def test_without_the_translation_extension_the_tag_cannot_translate() -> None:
    class _Tagging(AbstractExtension):
        @override
        def get_tags(self) -> tuple[type[TransTag]]:
            return (TransTag,)

    environment = create_environment(EnvironmentOptions(), jinja2.DictLoader({}), [_Tagging()], {})

    with pytest.raises(LogicError, match="translation extension"):
        _ = await environment.from_string("{% trans %}Hello{% endtrans %}").render_async()

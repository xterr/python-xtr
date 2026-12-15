from __future__ import annotations

from typing import TYPE_CHECKING

import jinja2
import pytest
from xtr_translation import ArrayLoader, Translator

from xtr_jinja.environment_factory import create_environment
from xtr_jinja.environment_options import EnvironmentOptions
from xtr_jinja.extension.translation_extension import TranslationExtension

if TYPE_CHECKING:
    from collections.abc import Mapping

pytestmark = pytest.mark.anyio


def _translator() -> Translator:
    translator = Translator("en")
    translator.add_loader("array", ArrayLoader())
    translator.add_resource("array", {"hi": "hi from messages"}, "en")
    translator.add_resource("array", {"hi": "hi from admin"}, "en", "admin")
    translator.add_resource("array", {"hi": "hi from shop"}, "en", "shop")
    return translator


async def _render(templates: Mapping[str, str], name: str = "page") -> str:
    environment = create_environment(
        EnvironmentOptions(),
        jinja2.DictLoader(templates),
        [TranslationExtension(_translator())],
        {},
    )
    return await environment.get_template(name).render_async(domain="shop")


async def test_the_filter_and_the_tag_after_it_read_the_default_domain() -> None:
    rendered = await _render(
        {"page": "{% trans_default_domain 'admin' %}{{ 'hi'|trans }}|{% trans %}hi{% endtrans %}"}
    )

    assert rendered == "hi from admin|hi from admin"


async def test_a_message_before_it_keeps_the_default() -> None:
    rendered = await _render({"page": "{{ 'hi'|trans }}{% trans_default_domain 'admin' %}"})

    assert rendered == "hi from messages"


async def test_a_domain_named_wins_over_it() -> None:
    rendered = await _render(
        {
            "page": "{% trans_default_domain 'admin' %}"
            "{{ 'hi'|trans(domain='shop') }}|{{ 'hi'|trans({}, 'messages') }}|"
            "{% trans from 'shop' %}hi{% endtrans %}"
        }
    )

    assert rendered == "hi from shop|hi from messages|hi from shop"


async def test_a_filter_given_parameters_reads_it_too() -> None:
    rendered = await _render({"page": "{% trans_default_domain 'admin' %}{{ 'hi'|trans({}) }}"})

    assert rendered == "hi from admin"


async def test_it_may_be_any_expression() -> None:
    rendered = await _render({"page": "{% trans_default_domain domain %}{{ 'hi'|trans }}"})

    assert rendered == "hi from shop"


async def test_it_reaches_the_blocks_of_its_template() -> None:
    rendered = await _render(
        {
            "layout": "[{% block body %}{% endblock %}]{{ 'hi'|trans }}",
            "page": "{% extends 'layout' %}{% trans_default_domain 'admin' %}"
            "{% block body %}{{ 'hi'|trans }}{% endblock %}",
        }
    )

    # The layout's own message keeps the default domain: the tag reaches its template only.
    assert rendered == "[hi from admin]hi from messages"


async def test_set_in_a_block_it_stops_at_the_end_of_the_block() -> None:
    rendered = await _render(
        {
            "page": "{% block a %}{% trans_default_domain 'admin' %}{{ 'hi'|trans }}{% endblock %}"
            "|{% block b %}{{ 'hi'|trans }}{% endblock %}"
        }
    )

    assert rendered == "hi from admin|hi from messages"


async def test_a_later_one_replaces_it_from_there_on() -> None:
    rendered = await _render(
        {
            "page": "{% trans_default_domain 'admin' %}{{ 'hi'|trans }}|"
            "{% block a %}{% trans_default_domain 'shop' %}{{ 'hi'|trans }}{% endblock %}|"
            "{{ 'hi'|trans }}"
        }
    )

    assert rendered == "hi from admin|hi from shop|hi from admin"


async def test_an_included_template_keeps_the_default() -> None:
    rendered = await _render(
        {
            "page": "{% trans_default_domain 'admin' %}{% include 'part' %}",
            "part": "{{ 'hi'|trans }}",
        }
    )

    assert rendered == "hi from messages"

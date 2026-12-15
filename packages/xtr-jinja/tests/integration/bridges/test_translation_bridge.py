"""End-to-end: with the translation bundle active, templates translate, and are searched."""

from __future__ import annotations

from dataclasses import replace
from pathlib import Path
from typing import TYPE_CHECKING, override

import jinja2
import pytest
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle, bundle_active
from xtr_translation import ExtractorInterface, MessageCatalogue
from xtr_translation.bundle import TranslationBundle, TranslationConfig

from xtr_jinja import TemplateRendererInterface
from xtr_jinja.bundle import JinjaBundle, JinjaConfig
from xtr_jinja.translation import TemplateExtractor

if TYPE_CHECKING:
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio

FIXTURE = Path(__file__).parents[2] / "fixtures" / "bridge_translation"


@as_bundle("bridge_translation_settings")
class _Settings(Bundle):
    """Reads the fixture's translations and templates, keeping nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        if bundle_active(builder, "translation"):
            builder.prepend_extension_config(
                TranslationConfig,
                lambda config: replace(
                    config, default_path=str(FIXTURE / "translations"), cache_dir=None
                ),
            )
        builder.prepend_extension_config(
            JinjaConfig,
            lambda config: replace(config, default_path=str(FIXTURE / "templates"), cache=False),
        )


def _kernel(*bundles: type[AnyBundle]) -> Kernel:
    listed: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        _Settings: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    return Kernel("xtr_jinja", env="test", bundles=listed, resources=())


async def _render_string(source: str) -> str:
    async with await _kernel(TranslationBundle).boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        return await environment.from_string(source).render_async()


async def test_a_message_is_translated_by_the_application_translator() -> None:
    assert await _render_string("{{ 'hello'|trans(domain='messages', locale='fr') }}") == "bonjour"


async def test_a_message_missing_from_its_domain_stays_as_written() -> None:
    assert await _render_string("{{ 'hello'|trans(domain='nowhere', locale='fr') }}") == "hello"


async def test_a_template_translates_with_its_default_domain_and_plurals() -> None:
    async with await _kernel(TranslationBundle).boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        rendered = await renderer.render("page.html.j2", {"apples": 2})

    assert rendered.split("\n")[:3] == [
        "<h1>bienvenue, administrateur</h1>",
        "<p>2 pommes</p>",
        "<p>goodbye</p>",
    ]


async def test_the_translation_extract_runs_the_template_extractor() -> None:
    async with await _kernel(TranslationBundle).boot() as booted:
        chain = await booted.container.get(ExtractorInterface)
        named = await booted.container.get(ExtractorInterface, "jinja")
        catalogue = MessageCatalogue("fr")
        chain.extract(str(FIXTURE / "templates"), catalogue)

    assert isinstance(named, TemplateExtractor)
    assert catalogue.all() == {
        "admin": {"hello": "hello"},
        "messages": {"%count% apples": "%count% apples"},
        "mail": {"goodbye": "goodbye"},
    }


async def test_without_translation_a_template_using_the_filter_does_not_compile() -> None:
    async with await _kernel().boot() as booted:
        environment = await booted.container.get(jinja2.Environment)

    with pytest.raises(jinja2.TemplateAssertionError, match="trans"):
        _ = environment.compile("{{ 'hello'|trans }}")

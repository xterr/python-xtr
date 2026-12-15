"""End-to-end: with the serializer bundle active, templates serialize values."""

from __future__ import annotations

from dataclasses import dataclass, replace
from typing import TYPE_CHECKING, final, override

import jinja2
import pytest
from xtr_dependency_injection import Bundle, ContainerBuilder, Kernel, as_bundle
from xtr_serializer.bundle import SerializerBundle

from xtr_jinja.bundle import JinjaBundle, JinjaConfig

if TYPE_CHECKING:
    from xtr_dependency_injection.bundle.bundle import AnyBundle

pytestmark = pytest.mark.anyio


@final
@dataclass(frozen=True, slots=True)
class Book:
    title: str
    pages: int


@as_bundle("bridge_serializer_settings")
class _Settings(Bundle):
    """Keeps nothing compiled on disk."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        builder.prepend_extension_config(JinjaConfig, lambda config: replace(config, cache=False))


async def _environment(*bundles: type[AnyBundle]) -> jinja2.Environment:
    listed: dict[type[AnyBundle], dict[str, bool]] = {
        JinjaBundle: {"all": True},
        _Settings: {"all": True},
    }
    listed.update({bundle: {"all": True} for bundle in bundles})
    kernel = Kernel("xtr_jinja", env="test", bundles=listed, resources=())
    async with await kernel.boot() as booted:
        return await booted.container.get(jinja2.Environment)


async def test_a_value_is_serialized_by_the_application_serializer() -> None:
    environment = await _environment(SerializerBundle)

    rendered = await environment.from_string(
        "{% autoescape false %}{{ book|serialize }} {{ (book|normalize).pages }}{% endautoescape %}"
    ).render_async(book=Book("Dune", 412))

    assert rendered == '{"title":"Dune","pages":412} 412'


async def test_without_the_serializer_a_template_serializing_does_not_compile() -> None:
    environment = await _environment()

    with pytest.raises(jinja2.TemplateAssertionError, match="serialize"):
        _ = environment.compile("{{ book|serialize }}")

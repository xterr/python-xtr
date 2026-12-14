"""End-to-end: an application listing JinjaBundle renders its own and its bundles' templates."""

from __future__ import annotations

from typing import TYPE_CHECKING

import jinja2
import pytest
from xtr_dependency_injection import Kernel

from xtr_jinja import TemplateRendererInterface

if TYPE_CHECKING:
    from collections.abc import Mapping

pytestmark = pytest.mark.anyio

APP = "tests.fixtures.app_jinja"


async def _render(name: str, context: Mapping[str, object] | None = None) -> str:
    async with await Kernel(APP, env="test").boot() as booted:
        renderer = await booted.container.get(TemplateRendererInterface)
        return await renderer.render(name, context)


async def _render_string(source: str) -> str:
    async with await Kernel(APP, env="test").boot() as booted:
        environment = await booted.container.get(jinja2.Environment)
        return await environment.from_string(source).render_async()


async def test_a_bundle_template_renders_under_the_bundle_name_escaped() -> None:
    assert await _render("@fixture/hello.html.j2", {"name": "<x>"}) == "Hello &lt;x&gt;!"


async def test_the_application_copy_of_a_bundle_template_wins() -> None:
    rendered = await _render("@fixture/overridden.html.j2")

    # The application's copy includes the one it replaces, through the bundle-only namespace.
    assert rendered == "the application's copy, over the bundle's copy"


async def test_the_bundle_copy_stays_reachable_past_the_override() -> None:
    assert await _render("@!fixture/overridden.html.j2") == "the bundle's copy"


async def test_a_configured_directory_is_read_under_its_namespace() -> None:
    rendered = await _render("@emails/welcome.txt.j2", {"name": "<Ana>"})

    assert rendered == "Welcome to Bookshop, <Ana>"


async def test_a_name_without_namespace_is_read_from_the_default_path() -> None:
    assert await _render("page.html.j2") == "Bookshop: ABC cba (test)"


async def test_a_configured_global_reaches_every_template() -> None:
    assert await _render_string("{{ site_name }}") == "Bookshop"


async def test_an_extension_service_adds_its_filters() -> None:
    assert await _render_string("{{ 'abc'|shout }}") == "ABC"


async def test_a_service_declaring_a_filter_on_a_method_adds_it() -> None:
    assert await _render_string("{{ 'abc'|reverse }}") == "cba"


async def test_the_application_variable_reaches_every_template() -> None:
    assert await _render_string("{{ app.environment }}") == "test"

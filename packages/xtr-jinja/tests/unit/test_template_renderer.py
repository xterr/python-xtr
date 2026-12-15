from __future__ import annotations

import traceback
from contextlib import aclosing

import jinja2
import pytest

from xtr_jinja.exception import LogicError
from xtr_jinja.template_renderer import TemplateRenderer

pytestmark = pytest.mark.anyio

_TEMPLATES = {
    "hello.html.j2": "Hello {{ name }}",
    "chunks.html.j2": "a{% for item in items %}{{ item }}{% endfor %}z",
    "layout.html.j2": "<{% block title %}{{ name }}{% endblock %}>{% block empty %}{% endblock %}",
    "broken.html.j2": "{% block title %}\n\n{{ 1 // zero }}{% endblock %}",
    "base.html.j2": (
        "<{% block title %}Base{% endblock %}>{% block footer %}By {{ name }}{% endblock %}"
    ),
    "child.html.j2": (
        '{% extends "base.html.j2" %}{% block title %}{{ super() }} | Child{% endblock %}'
    ),
    "grandchild.html.j2": (
        '{% extends "child.html.j2" %}{% block title %}{{ super() }} | Grandchild{% endblock %}'
    ),
    "chosen.html.j2": "{% extends layout %}{% block title %}Chosen{% endblock %}",
    "loop.html.j2": '{% extends "loop.html.j2" %}{% block title %}Loop{% endblock %}',
}


def _renderer() -> TemplateRenderer:
    environment = jinja2.Environment(
        loader=jinja2.DictLoader(_TEMPLATES), autoescape=True, enable_async=True
    )
    return TemplateRenderer(environment)


async def test_it_renders_a_template_with_the_context_given() -> None:
    assert await _renderer().render("hello.html.j2", {"name": "<Ana>"}) == "Hello &lt;Ana&gt;"


async def test_it_renders_a_template_without_a_context() -> None:
    assert await _renderer().render("hello.html.j2") == "Hello "


async def test_it_streams_a_template_piece_by_piece() -> None:
    chunks = [chunk async for chunk in _renderer().stream("chunks.html.j2", {"items": [1, 2]})]

    assert chunks == ["a", "1", "2", "z"]


async def test_a_stream_read_in_part_is_closed_by_aclosing() -> None:
    async with aclosing(_renderer().stream("chunks.html.j2", {"items": [1, 2]})) as chunks:
        first = await anext(chunks)

    assert first == "a"
    with pytest.raises(StopAsyncIteration):
        _ = await anext(chunks)


async def test_it_streams_a_template_without_a_context() -> None:
    chunks = [chunk async for chunk in _renderer().stream("hello.html.j2")]

    assert "".join(chunks) == "Hello "


async def test_it_renders_one_block_of_a_template() -> None:
    rendered = await _renderer().render_block("layout.html.j2", "title", {"name": "<Ana>"})

    assert rendered == "&lt;Ana&gt;"


async def test_a_block_renders_without_a_context() -> None:
    assert await _renderer().render_block("layout.html.j2", "title") == ""


async def test_a_block_the_template_does_not_define_renders_empty() -> None:
    assert await _renderer().render_block("layout.html.j2", "missing") == ""


async def test_a_block_calling_super_renders_the_block_it_overrides() -> None:
    assert await _renderer().render_block("child.html.j2", "title") == "Base | Child"


async def test_a_block_only_the_parent_defines_renders_as_the_parent_has_it() -> None:
    rendered = await _renderer().render_block("child.html.j2", "footer", {"name": "Ana"})

    assert rendered == "By Ana"


async def test_a_block_reaches_its_grandparent_through_every_level() -> None:
    rendered = await _renderer().render_block("grandchild.html.j2", "title")

    assert rendered == "Base | Child | Grandchild"


async def test_a_block_no_template_of_the_chain_defines_renders_empty() -> None:
    assert await _renderer().render_block("grandchild.html.j2", "missing") == ""


async def test_a_template_choosing_its_parent_as_it_renders_renders_its_own_blocks_only() -> None:
    renderer = _renderer()
    context = {"layout": "base.html.j2", "name": "Ana"}

    rendered = [
        await renderer.render_block("chosen.html.j2", block, context)
        for block in ("title", "footer")
    ]

    assert rendered == ["Chosen", ""]


async def test_a_template_extending_itself_is_refused() -> None:
    with pytest.raises(jinja2.TemplateRuntimeError, match=r"'loop\.html\.j2' extends itself"):
        _ = await _renderer().render_block("loop.html.j2", "title")


async def test_an_error_in_a_block_points_at_the_template_line() -> None:
    with pytest.raises(ZeroDivisionError) as raised:
        _ = await _renderer().render_block("broken.html.j2", "title", {"zero": 0})

    frames = traceback.extract_tb(raised.value.__traceback__)
    assert (frames[-1].filename, frames[-1].lineno) == ("<template>", 3)


async def test_a_template_that_does_not_exist_is_reported() -> None:
    with pytest.raises(jinja2.TemplateNotFound):
        _ = await _renderer().render("missing.html.j2")


def test_a_synchronous_environment_is_refused() -> None:
    environment = jinja2.Environment(loader=jinja2.DictLoader(_TEMPLATES), autoescape=True)

    with pytest.raises(LogicError, match="enable_async"):
        _ = TemplateRenderer(environment)

from __future__ import annotations

import jinja2

from xtr_jinja.template_renderer import TemplateRenderer
from xtr_jinja.template_renderer_interface import TemplateRendererInterface


def test_the_template_renderer_is_a_template_renderer() -> None:
    environment = jinja2.Environment(autoescape=True, enable_async=True)

    assert isinstance(TemplateRenderer(environment), TemplateRendererInterface)


def test_an_object_rendering_no_block_is_not_a_template_renderer() -> None:
    class Partial:
        async def render(self, name: str) -> str:
            return name

    assert not isinstance(Partial(), TemplateRendererInterface)

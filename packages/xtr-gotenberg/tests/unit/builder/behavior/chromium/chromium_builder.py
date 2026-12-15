"""A builder made of every chromium behaviour, for the tests of those behaviours.

It sends to the chromium HTML route, which reads every field these behaviours write, so its
requests can be checked against the pinned field table as a real builder's are. Its
templates are rendered by a real template renderer, reading them from memory.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Final, final, override

import jinja2
from xtr_jinja import TemplateRenderer

from tests.support.recording_client import RecordingClient
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import StagesBehavior
from xtr_gotenberg.builder.behavior.chromium import (
    AssetBehavior,
    ContentBehavior,
    CookieBehavior,
    CustomHttpHeadersBehavior,
    EmulatedMediaFeaturesBehavior,
    EmulatedMediaTypeBehavior,
    FailOnBehavior,
    HeaderFooterBehavior,
    PerformanceModeBehavior,
    WaitBeforeRenderingBehavior,
)
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

if TYPE_CHECKING:
    from xtr_jinja import TemplateRendererInterface

    from xtr_gotenberg.client import GotenbergClientInterface

__all__ = ["RENDERER", "TEMPLATES", "ChromiumBuilder", "chromium_builder", "template_renderer"]

TEMPLATES: Final = {
    "page.html.j2": "<h1>{{ title }}</h1>",
    "header.html.j2": "<header>{{ title }}</header>",
    "footer.html.j2": "<footer>{{ title }}</footer>",
    "broken.html.j2": "{{ 1 // 0 }}",
    "builder.html.j2": "{{ record(_gotenberg_builder) }}",
    "asset.html.j2": '{% set _ = _gotenberg_builder.add_asset(asset) %}<img src="logo.png">',
}
"""The templates :data:`RENDERER` renders, by name."""


def template_renderer() -> TemplateRenderer:
    """Return a renderer of :data:`TEMPLATES`, through an async environment of its own."""
    return TemplateRenderer(
        jinja2.Environment(loader=jinja2.DictLoader(TEMPLATES), enable_async=True, autoescape=True)
    )


RENDERER: Final = template_renderer()
"""The renderer a :func:`chromium_builder` renders with unless told."""


@final
class ChromiumBuilder(
    ContentBehavior,
    HeaderFooterBehavior,
    AssetBehavior,
    CookieBehavior,
    CustomHttpHeadersBehavior,
    EmulatedMediaTypeBehavior,
    EmulatedMediaFeaturesBehavior,
    FailOnBehavior,
    PerformanceModeBehavior,
    WaitBeforeRenderingBehavior,
    StagesBehavior,
    AbstractFileBuilder,
):
    """Sends to ``forms/chromium/convert/html``: a page, printed to PDF."""

    def __init__(
        self,
        client: GotenbergClientInterface,
        template_renderer: TemplateRendererInterface | None,
        asset_base_dir_formatter: AssetBaseDirFormatter,
    ) -> None:
        super().__init__(client, CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)))
        self._renderer_given: TemplateRendererInterface | None = template_renderer
        self._formatter: AssetBaseDirFormatter = asset_base_dir_formatter

    @property
    @override
    def _endpoint(self) -> str:
        return "forms/chromium/convert/html"

    @property
    @override
    def _template_renderer(self) -> TemplateRendererInterface | None:
        return self._renderer_given

    @property
    @override
    def _asset_base_dir_formatter(self) -> AssetBaseDirFormatter:
        return self._formatter

    @override
    def _validate(self) -> None:
        self._require_content()


def chromium_builder(
    *,
    template_renderer: TemplateRendererInterface | None = RENDERER,
    assets_directory: Path | None = None,
    client: GotenbergClientInterface | None = None,
) -> ChromiumBuilder:
    """A builder talking to a recording client and a server at the pinned release.

    Args:
        template_renderer: What renders its templates; ``None`` for none at all.
        assets_directory: Where it finds assets and HTML files; none by default.
        client: What it sends to; a new recording client by default.
    """
    return ChromiumBuilder(
        RecordingClient() if client is None else client,
        template_renderer,
        AssetBaseDirFormatter(Path(), [] if assets_directory is None else [assets_directory]),
    )

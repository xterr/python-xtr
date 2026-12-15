"""The builder taking a screenshot of Markdown files, laid out in an HTML page."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_gotenberg.builder.abstract_file_builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import DownloadFromBehavior, WebhookBehavior
from xtr_gotenberg.builder.behavior.chromium import (
    AssetBehavior,
    ContentBehavior,
    CookieBehavior,
    CustomHttpHeadersBehavior,
    EmulatedMediaFeaturesBehavior,
    EmulatedMediaTypeBehavior,
    FailOnBehavior,
    PerformanceModeBehavior,
    WaitBeforeRenderingBehavior,
)
from xtr_gotenberg.builder.behavior.chromium.markdown_files_behavior import (
    MarkdownFilesBehavior,
)
from xtr_gotenberg.builder.behavior.chromium.screenshot_page_properties_behavior import (
    ScreenshotPagePropertiesBehavior,
)

if TYPE_CHECKING:
    from xtr_jinja import TemplateRendererInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.asset import AssetBaseDirFormatter
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["MarkdownScreenshotBuilder"]


@final
class MarkdownScreenshotBuilder(
    ContentBehavior,
    MarkdownFilesBehavior,
    AssetBehavior,
    CookieBehavior,
    CustomHttpHeadersBehavior,
    EmulatedMediaTypeBehavior,
    EmulatedMediaFeaturesBehavior,
    FailOnBehavior,
    PerformanceModeBehavior,
    WaitBeforeRenderingBehavior,
    ScreenshotPagePropertiesBehavior,
    DownloadFromBehavior,
    WebhookBehavior,
    AbstractFileBuilder,
):
    """Take a screenshot of Markdown files, as a PNG, JPEG or WebP image.

    Gotenberg turns each Markdown file into HTML in the page that holds it: the page, given
    with :meth:`content`, :meth:`content_raw` or :meth:`content_file`, names each file where
    it goes with ``{{ toHTML "notes.md" }}``. A page rendered from a template keeps that
    action out of the template's own syntax — ``{% raw %}{{ toHTML "notes.md" }}{% endraw %}``
    — so it reaches Gotenberg as it is. The Markdown files are given with :meth:`files`. No
    stage runs on an image.
    """

    def __init__(  # noqa: PLR0913, PLR0917 — every service the builder is built from
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
        asset_base_dir_formatter: AssetBaseDirFormatter,
        template_renderer: TemplateRendererInterface | None,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Start with no page and no Markdown to capture.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; shared by every builder.
            webhook_configuration_registry: The webhooks the application configured, which
                :meth:`webhook_configuration` names.
            asset_base_dir_formatter: Where the page, its assets and the Markdown files
                named by a short path are found.
            template_renderer: What renders a page given as a template; ``None`` when
                xtr-jinja is not installed, which leaves the page to be given as HTML.
            logger: Where the builder's behaviours report what they leave out. ``None``
                reports nothing.
        """
        super().__init__(client, version_fetcher, logger)
        self._webhook_registry: WebhookConfigurationRegistryInterface = (
            webhook_configuration_registry
        )
        self._asset_formatter: AssetBaseDirFormatter = asset_base_dir_formatter
        self._page_renderer: TemplateRendererInterface | None = template_renderer

    @property
    @override
    def _endpoint(self) -> str:
        """The route capturing Markdown files."""
        return "forms/chromium/screenshot/markdown"

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, by name."""
        return self._webhook_registry

    @property
    @override
    def _asset_base_dir_formatter(self) -> AssetBaseDirFormatter:
        """Where the page, its assets and the Markdown files named by a short path are found."""
        return self._asset_formatter

    @property
    @override
    def _template_renderer(self) -> TemplateRendererInterface | None:
        """What renders a page given as a template, if anything does."""
        return self._page_renderer

    @override
    def _validate(self) -> None:
        """Refuse a request with no page, or no Markdown file uploaded or downloaded.

        Raises:
            MissingRequiredFieldError: Naming what is missing.
        """
        self._require_content()
        self._require_markdown()

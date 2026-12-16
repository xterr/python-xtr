"""The builder printing Markdown files to PDF through Chromium, laid out in an HTML page."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_gotenberg.builder.abstract_file_builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import (
    ArchivesBehavior,
    DownloadFromBehavior,
    StagesBehavior,
    WebhookBehavior,
)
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
from xtr_gotenberg.builder.behavior.chromium.markdown_files_behavior import (
    MarkdownFilesBehavior,
)
from xtr_gotenberg.builder.behavior.chromium.pdf_page_properties_behavior import (
    PdfPagePropertiesBehavior,
)

if TYPE_CHECKING:
    from xtr_jinja import TemplateRendererInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.asset import AssetBaseDirFormatter
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["MarkdownPdfBuilder"]


@final
class MarkdownPdfBuilder(
    ContentBehavior,
    MarkdownFilesBehavior,
    HeaderFooterBehavior,
    AssetBehavior,
    CookieBehavior,
    CustomHttpHeadersBehavior,
    EmulatedMediaTypeBehavior,
    EmulatedMediaFeaturesBehavior,
    FailOnBehavior,
    PerformanceModeBehavior,
    WaitBeforeRenderingBehavior,
    PdfPagePropertiesBehavior,
    StagesBehavior,
    ArchivesBehavior,
    DownloadFromBehavior,
    WebhookBehavior,
    AbstractFileBuilder,
):
    """Print Markdown files to PDF, each turned into HTML in the page that holds it.

    The page, given with :meth:`content`, :meth:`content_raw` or :meth:`content_file`, holds
    text, comments and a ``{{ toHTML "notes.md" }}`` action where each file goes — Gotenberg
    answers anything else with a 400. A page rendered from a template keeps that action out of
    the template's own syntax — ``{% raw %}{{ toHTML "notes.md" }}{% endraw %}`` — so it
    reaches Gotenberg as it is. The Markdown files are given with :meth:`files`, downloaded,
    or unpacked from an archive. The stages then run on the PDF Chromium printed.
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
        """Start with no page and no Markdown to print.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; shared by every builder.
            webhook_configuration_registry: The webhooks the application configured, which
                :meth:`webhook_configuration` names.
            asset_base_dir_formatter: Where the page, its assets, the Markdown files, the
                header and the footer named by a short path are found.
            template_renderer: What renders a page, a header or a footer given as a template;
                ``None`` when xtr-jinja is not installed, which leaves them to be given as
                HTML.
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
        """The route printing Markdown files to PDF."""
        return "forms/chromium/convert/markdown"

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, by name."""
        return self._webhook_registry

    @property
    @override
    def _asset_base_dir_formatter(self) -> AssetBaseDirFormatter:
        """Where a file named by a short path is found."""
        return self._asset_formatter

    @property
    @override
    def _template_renderer(self) -> TemplateRendererInterface | None:
        """What renders a part given as a template, if anything does."""
        return self._page_renderer

    @override
    def _validate(self) -> None:
        """Refuse a request with no page, no Markdown, or a background Gotenberg cannot drop.

        Raises:
            MissingRequiredFieldError: When no page is given, or no Markdown file is given,
                downloaded or unpacked from an archive.
            InvalidBuilderConfigurationError: When the page's background is dropped but not
                printed.
        """
        self._require_content()
        self._require_markdown()
        self._check_background()

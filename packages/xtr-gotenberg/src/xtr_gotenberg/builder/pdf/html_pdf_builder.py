"""The builder printing an HTML page to PDF through Chromium."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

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

__all__ = ["HtmlPdfBuilder"]

# Gotenberg takes a downloaded file, or one unpacked from an archive, as if it had been
# uploaded: the page may be among them, which the builder cannot see.
_PAGE_GIVING_FIELDS: Final = ("downloadFrom", "archives")


@final
class HtmlPdfBuilder(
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
    PdfPagePropertiesBehavior,
    StagesBehavior,
    ArchivesBehavior,
    DownloadFromBehavior,
    WebhookBehavior,
    AbstractFileBuilder,
):
    """Print an HTML page to PDF, as Chromium prints it.

    The page is given as a template, as HTML or as a file, and sent as ``index.html``, with
    the images, fonts and style sheets it loads by name, and the header and footer printed
    on each of its pages. Gotenberg may also download the page, or unpack it from an archive.
    The stages then run on the PDF Chromium printed.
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
        """Start with no page to print.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; shared by every builder.
            webhook_configuration_registry: The webhooks the application configured, which
                :meth:`webhook_configuration` names.
            asset_base_dir_formatter: Finds a page, a header, a footer or an asset named by
                a relative path in the application's asset directories.
            template_renderer: Renders a page, a header or a footer given as a template;
                ``None`` without xtr-jinja, when only HTML and files are taken.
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
        """The route printing an HTML page to PDF."""
        return "forms/chromium/convert/html"

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, by name."""
        return self._webhook_registry

    @property
    @override
    def _asset_base_dir_formatter(self) -> AssetBaseDirFormatter:
        """Where a file named by a relative path is found."""
        return self._asset_formatter

    @property
    @override
    def _template_renderer(self) -> TemplateRendererInterface | None:
        """What renders a part given as a template, if anything does."""
        return self._page_renderer

    @override
    def _validate(self) -> None:
        """Refuse a request with no page, or a background Gotenberg cannot drop.

        Raises:
            MissingRequiredFieldError: When no page is given, and none may be downloaded or
                unpacked from an archive.
            InvalidBuilderConfigurationError: When the page's background is dropped but not
                printed.
        """
        bag = self.get_body_bag()
        if all(bag.get(field) is None for field in _PAGE_GIVING_FIELDS):
            self._require_content()
        self._check_background()

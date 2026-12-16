"""The builder printing the page at a URL to PDF through Chromium."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Self, final, override

from xtr_gotenberg.builder.abstract_file_builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import (
    ArchivesBehavior,
    DownloadFromBehavior,
    StagesBehavior,
    WebhookBehavior,
)
from xtr_gotenberg.builder.behavior.chromium import (
    AssetBehavior,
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
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage._option_checks import is_http_url

if TYPE_CHECKING:
    from xtr_jinja import TemplateRendererInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.asset import AssetBaseDirFormatter
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["UrlPdfBuilder"]

_URL: Final = "url"


@final
class UrlPdfBuilder(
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
    """Print the page at a URL to PDF, as Chromium prints it once it loaded the page.

    Chromium loads the page from Gotenberg's server: the URL has to reach the application
    from there. The header and the footer are given, like a page, from a template, as HTML or
    as a file. The stages then run on the PDF Chromium printed.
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
        """Start with no URL to print.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; shared by every builder.
            webhook_configuration_registry: The webhooks the application configured, which
                :meth:`webhook_configuration` names.
            asset_base_dir_formatter: Finds a header, a footer or an asset named by a
                relative path in the application's asset directories.
            template_renderer: Renders a header or a footer given as a template; ``None``
                without xtr-jinja, when only HTML and files are taken.
            logger: Where the builder's behaviours report what they leave out. ``None``
                reports nothing.
        """
        super().__init__(client, version_fetcher, logger)
        self._webhook_registry: WebhookConfigurationRegistryInterface = (
            webhook_configuration_registry
        )
        self._asset_formatter: AssetBaseDirFormatter = asset_base_dir_formatter
        self._page_renderer: TemplateRendererInterface | None = template_renderer

    def url(self, url: str) -> Self:
        """Give the URL of the page to print, in place of any given before.

        Args:
            url: An absolute ``http`` or ``https`` URL, the only ones Gotenberg loads.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``url`` is no such URL, which Gotenberg
                answers with a 400.
        """
        if not is_http_url(url):
            raise InvalidBuilderConfigurationError(
                f"Gotenberg prints the page at an absolute http:// or https:// URL; {url!r} given"
            )
        self.get_body_bag().set(_URL, url)
        return self

    @property
    @override
    def _endpoint(self) -> str:
        """The route printing the page at a URL to PDF."""
        return "forms/chromium/convert/url"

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
        """Refuse a request with no URL, or a background Gotenberg cannot drop.

        Raises:
            MissingRequiredFieldError: When no URL is given.
            InvalidBuilderConfigurationError: When the page's background is dropped but not
                printed.
        """
        if self.get_body_bag().get(_URL) is None:
            raise MissingRequiredFieldError(
                "The route needs the page to print: give its URL with url()"
            )
        self._check_background()

"""The builder taking a screenshot of the page at a URL."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, Self, final, override

from xtr_gotenberg.builder.abstract_file_builder import AbstractFileBuilder
from xtr_gotenberg.builder.behavior import DownloadFromBehavior, WebhookBehavior
from xtr_gotenberg.builder.behavior.chromium import (
    CookieBehavior,
    CustomHttpHeadersBehavior,
    EmulatedMediaFeaturesBehavior,
    EmulatedMediaTypeBehavior,
    FailOnBehavior,
    PerformanceModeBehavior,
    WaitBeforeRenderingBehavior,
)
from xtr_gotenberg.builder.behavior.chromium.screenshot_page_properties_behavior import (
    ScreenshotPagePropertiesBehavior,
)
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage._option_checks import is_http_url

if TYPE_CHECKING:
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["UrlScreenshotBuilder"]

_URL: Final = "url"


@final
class UrlScreenshotBuilder(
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
    """Take a screenshot of the page at a URL, as a PNG, JPEG or WebP image.

    Chromium, in the Gotenberg server, opens the page itself: the URL is one the server
    reaches, and the page loads its own assets from where it lives, so none is uploaded.
    No stage runs on an image.
    """

    def __init__(
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Start with no page to capture.

        Args:
            client: What sends the request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; shared by every builder.
            webhook_configuration_registry: The webhooks the application configured, which
                :meth:`webhook_configuration` names.
            logger: Where the builder's behaviours report what they leave out. ``None``
                reports nothing.
        """
        super().__init__(client, version_fetcher, logger)
        self._webhook_registry: WebhookConfigurationRegistryInterface = (
            webhook_configuration_registry
        )

    def url(self, url: str) -> Self:
        """Give the page to capture, in place of any given before.

        Args:
            url: An absolute ``http`` or ``https`` URL the Gotenberg server reaches.

        Returns:
            This builder.

        Raises:
            InvalidBuilderConfigurationError: When ``url`` is no such URL: Gotenberg opens no
                other, and a page on the application's own disk is given to the HTML
                screenshot builder instead.
        """
        if not is_http_url(url):
            raise InvalidBuilderConfigurationError(
                f"A URL screenshot opens an absolute http or https URL, naming its host; "
                f"{url!r} given"
            )
        self.get_body_bag().set(_URL, url)
        return self

    @property
    @override
    def _endpoint(self) -> str:
        """The route capturing the page at a URL."""
        return "forms/chromium/screenshot/url"

    @property
    @override
    def _webhook_configuration_registry(self) -> WebhookConfigurationRegistryInterface:
        """The webhooks the application configured, by name."""
        return self._webhook_registry

    @override
    def _validate(self) -> None:
        """Refuse a request with no page to capture.

        Raises:
            MissingRequiredFieldError: When no URL was given.
        """
        if self.get_body_bag().get(_URL) is None:
            raise MissingRequiredFieldError(
                "The route needs the page to capture: give it with url()"
            )

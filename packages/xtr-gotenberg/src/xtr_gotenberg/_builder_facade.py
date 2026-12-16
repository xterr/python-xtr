"""What the PDF and the screenshot facades share: making a builder from long-lived services."""

from __future__ import annotations

from collections.abc import Callable
from typing import TYPE_CHECKING, ClassVar

if TYPE_CHECKING:
    from xtr_jinja import TemplateRendererInterface
    from xtr_logging_contracts import LoggerInterface

    from xtr_gotenberg.asset import AssetBaseDirFormatter
    from xtr_gotenberg.builder import AbstractBuilder
    from xtr_gotenberg.client import GotenbergClientInterface
    from xtr_gotenberg.configurator import BuilderConfigurator
    from xtr_gotenberg.version import CheckedVersionFetcher
    from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

__all__ = ["BuilderFacade"]

type _ContentBuilderClass[BuilderT] = Callable[
    [
        GotenbergClientInterface,
        CheckedVersionFetcher,
        WebhookConfigurationRegistryInterface,
        AssetBaseDirFormatter,
        TemplateRendererInterface | None,
        LoggerInterface | None,
    ],
    BuilderT,
]
type _WebhookBuilderClass[BuilderT] = Callable[
    [
        GotenbergClientInterface,
        CheckedVersionFetcher,
        WebhookConfigurationRegistryInterface,
        LoggerInterface | None,
    ],
    BuilderT,
]
type _ReadBuilderClass[BuilderT] = Callable[
    [GotenbergClientInterface, CheckedVersionFetcher, LoggerInterface | None], BuilderT
]


class BuilderFacade:
    """Makes a new builder per call, from services that live as long as the application.

    A builder is made for one document, so a facade never hands out the same one twice; what
    it holds is only what every builder is made from, shared by all of them, and the
    defaults the application configured, set on each builder before it is handed out.
    """

    __slots__: ClassVar[tuple[str, ...]] = (
        "_asset_base_dir_formatter",
        "_builder_configurator",
        "_client",
        "_logger",
        "_template_renderer",
        "_version_fetcher",
        "_webhook_configuration_registry",
    )

    def __init__(  # noqa: PLR0913, PLR0917 — every service a builder is made from
        self,
        client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
        asset_base_dir_formatter: AssetBaseDirFormatter,
        template_renderer: TemplateRendererInterface | None,
        builder_configurator: BuilderConfigurator,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Make builders from these services; nothing is made, read or sent yet.

        Args:
            client: What sends each builder's request.
            version_fetcher: Says which release the server runs, refusing one this library
                cannot talk to; a checked fetcher, so a dated server is reported once.
            webhook_configuration_registry: The webhooks the application configured, which a
                builder names with ``webhook_configuration()``.
            asset_base_dir_formatter: Finds a page, a header, a footer or an asset named by
                a relative path in the application's asset directories.
            template_renderer: Renders a part given as a template; ``None`` without
                xtr-jinja, when only HTML and files are taken.
            builder_configurator: Sets the defaults the application configured on each
                builder before it is handed out.
            logger: Where the builders report what they leave out. ``None`` reports nothing.
        """
        self._client: GotenbergClientInterface = client
        self._version_fetcher: CheckedVersionFetcher = version_fetcher
        self._webhook_configuration_registry: WebhookConfigurationRegistryInterface = (
            webhook_configuration_registry
        )
        self._asset_base_dir_formatter: AssetBaseDirFormatter = asset_base_dir_formatter
        self._template_renderer: TemplateRendererInterface | None = template_renderer
        self._builder_configurator: BuilderConfigurator = builder_configurator
        self._logger: LoggerInterface | None = logger

    def _content_builder[BuilderT: AbstractBuilder[object, object]](
        self, builder_class: _ContentBuilderClass[BuilderT]
    ) -> BuilderT:
        """Return a new builder sending pages, headers or assets, defaults set."""
        return self._builder_configurator.configure(
            builder_class(
                self._client,
                self._version_fetcher,
                self._webhook_configuration_registry,
                self._asset_base_dir_formatter,
                self._template_renderer,
                self._logger,
            )
        )

    def _webhook_builder[BuilderT: AbstractBuilder[object, object]](
        self, builder_class: _WebhookBuilderClass[BuilderT]
    ) -> BuilderT:
        """Return a new builder of a route making a file a webhook may receive, defaults set."""
        return self._builder_configurator.configure(
            builder_class(
                self._client,
                self._version_fetcher,
                self._webhook_configuration_registry,
                self._logger,
            )
        )

    def _read_builder[BuilderT: AbstractBuilder[object, object]](
        self, builder_class: _ReadBuilderClass[BuilderT]
    ) -> BuilderT:
        """Return a new builder of a route reading PDFs, defaults set."""
        return self._builder_configurator.configure(
            builder_class(self._client, self._version_fetcher, self._logger)
        )

"""The xtr-gotenberg bundle: the facades an application makes documents through.

An application listing :class:`GotenbergBundle` — which brings the HTTP client bundle with it —
gets :class:`~xtr_gotenberg.GotenbergInterface` and the two facades it hands out, every builder
made from one client, one version check, the configured webhooks, asset directories and
defaults. Gotenberg is reached through the scoped HTTP client the configuration names,
``gotenberg`` unless told otherwise, whose base URI is the server's. Without that client the
bundle still builds and boots, and asking for Gotenberg fails naming the client and
``GOTENBERG_DSN`` — before anything is sent, through any other client.

A page is rendered from a template while the jinja bundle is active, and the builders report
to the ``gotenberg`` logging channel while the logging bundle is. Nothing is requested and no
asset is looked for until a document is made.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import Bundle, as_bundle, bundle_active, required_bundle
from xtr_http_client.bundle import HttpClientBundle, HttpClientConfig

from xtr_gotenberg.client import GotenbergClient, GotenbergClientInterface
from xtr_gotenberg.gotenberg import Gotenberg
from xtr_gotenberg.gotenberg_interface import GotenbergInterface
from xtr_gotenberg.gotenberg_pdf import GotenbergPdf
from xtr_gotenberg.gotenberg_pdf_interface import GotenbergPdfInterface
from xtr_gotenberg.gotenberg_screenshot import GotenbergScreenshot
from xtr_gotenberg.gotenberg_screenshot_interface import GotenbergScreenshotInterface
from xtr_gotenberg.webhook import WebhookConfigurationRegistryInterface

from ._factories import (
    GOTENBERG_CHANNEL,
    asset_base_dir_formatter,
    builder_configurator,
    checked_version_fetcher,
    facade_factory,
    gotenberg,
    gotenberg_client_factory,
    missing_gotenberg_client_factory,
    webhook_configuration_registry,
    webhook_factory,
)
from ._jinja import register_template_helpers
from ._lazy_webhook_configuration_registry import LazyWebhookConfigurationRegistry
from ._profiler import register_profiler
from .gotenberg_config import GotenbergConfig

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["GotenbergBundle"]


@final
@required_bundle(HttpClientBundle)
@as_bundle("gotenberg", config=GotenbergConfig)
class GotenbergBundle(Bundle[GotenbergConfig]):
    """Registers the client, what every builder is made from, and the facades."""

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        """When ``logging`` is active, add the ``gotenberg`` channel to its configuration."""
        if not bundle_active(builder, "logging"):
            return
        # Logging is an optional peer, importable only once it is active.
        from xtr_logging.bundle import LoggingConfig  # noqa: PLC0415 — optional peer

        def add_gotenberg_channel(config: LoggingConfig) -> LoggingConfig:
            return config.with_channels(GOTENBERG_CHANNEL)

        builder.prepend_extension_config(LoggingConfig, add_gotenberg_channel)

    @override
    def load_extension(
        self,
        config: GotenbergConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Register every service as a singleton built the first time it is asked for.

        The scoped client is the HTTP client bundle's to make, from its own configuration:
        when it holds none under the name ``config`` gives, the client is registered all the
        same, so the container builds and boots, but asking for it fails naming what to
        configure. No other HTTP client is sent through in its place.

        Each service is handed the part of ``config`` it reads, and each webhook is a service
        of its own, built the first time a builder sends to it: a variable a webhook reads from
        the environment is read then, and an unset one fails that request alone.

        A service of a peer that is not active — the logging channel, the template renderer —
        is handed as ``None`` rather than asked for.
        """
        # Only the client's name is read here, as it decides what the container holds; every
        # other setting is read by the factory needing it, once its variables are read.
        scoped_clients = builder.get_extension_config(HttpClientConfig).scoped_clients
        _ = services.set(
            gotenberg_client_factory(config.http_client)
            if config.http_client in scoped_clients
            else missing_gotenberg_client_factory(config.http_client)
        )
        services.alias(GotenbergClientInterface, GotenbergClient)
        register_profiler(services, builder)

        templated = bundle_active(builder, "jinja")
        register_template_helpers(services, builder)
        without_logger: dict[str, object] = (
            {} if bundle_active(builder, "logging") else {"logger": None}
        )
        without_peers = {**without_logger, **({} if templated else {"template_renderer": None})}

        _ = services.set(checked_version_fetcher).set_arguments(
            {**without_logger, "version": config.version}
        )
        for name, webhook in config.webhooks.items():
            _ = services.set(webhook_factory(name), qualifier=name).set_argument(
                "webhook_config", webhook
            )
        _ = services.set(webhook_configuration_registry)
        services.alias(WebhookConfigurationRegistryInterface, LazyWebhookConfigurationRegistry)
        _ = services.set(asset_base_dir_formatter).set_arguments(
            {"assets_directory": config.assets_directory, "project_dir": "%kernel.project_dir%"}
        )
        _ = services.set(builder_configurator).set_argument(
            "default_options", config.default_options
        )
        pdf = facade_factory(GotenbergPdf, templated=templated)
        _ = services.set(pdf).set_arguments(without_peers)
        screenshot = facade_factory(GotenbergScreenshot, templated=templated)
        _ = services.set(screenshot).set_arguments(without_peers)
        services.alias(GotenbergPdfInterface, GotenbergPdf)
        services.alias(GotenbergScreenshotInterface, GotenbergScreenshot)
        _ = services.set(gotenberg)
        services.alias(GotenbergInterface, Gotenberg)

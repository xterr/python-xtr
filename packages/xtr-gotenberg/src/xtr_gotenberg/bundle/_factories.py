"""What the bundle registers: the client, what every builder is made from, and the facades.

The container reads each factory's annotations at runtime to key the service and to know what
to hand it, so everything they name is imported here, not only while type checking. Where what
a factory is handed depends on the build — the scoped HTTP client the configuration names,
whether the jinja bundle is active — its annotations are written onto it here rather than in
its signature.

Each factory is handed the part of the configuration it needs as an argument of its own,
rather than read while building or handed the whole configuration: a value read from the
environment is then read when the service needing it is built, and only that service's. A
webhook's are read when a builder first sends to it, so one left unset keeps no other document
from being made.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Annotated, Final

from xtr_dependency_injection import ServiceLocator, Target, named_factory
from xtr_http_client_contracts import HttpClientInterface
from xtr_logging_contracts import LoggerInterface

from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.client import GotenbergClient, GotenbergClientInterface
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.exception import GotenbergRuntimeError
from xtr_gotenberg.gotenberg import Gotenberg
from xtr_gotenberg.gotenberg_pdf import GotenbergPdf
from xtr_gotenberg.gotenberg_pdf_interface import GotenbergPdfInterface
from xtr_gotenberg.gotenberg_screenshot import GotenbergScreenshot
from xtr_gotenberg.gotenberg_screenshot_interface import GotenbergScreenshotInterface
from xtr_gotenberg.value_object import Version
from xtr_gotenberg.version import CheckedVersionFetcher, HttpVersionFetcher, StaticVersionFetcher
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistryInterface

from ._builder_defaults import builder_defaults
from ._lazy_webhook_configuration_registry import LazyWebhookConfigurationRegistry
from .default_options_config import DefaultOptionsConfig
from .webhook_config import WebhookConfig

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_jinja import TemplateRendererInterface

__all__ = [
    "GOTENBERG_CHANNEL",
    "asset_base_dir_formatter",
    "builder_configurator",
    "checked_version_fetcher",
    "facade_factory",
    "gotenberg",
    "gotenberg_client_factory",
    "missing_gotenberg_client_factory",
    "webhook_configuration_registry",
    "webhook_factory",
]

GOTENBERG_CHANNEL: Final = "gotenberg"
"""The logging channel the builders and the version check report to."""

_CHANNEL_LOGGER: Final = Annotated[LoggerInterface, Target(GOTENBERG_CHANNEL)]


def gotenberg_client_factory(http_client_name: str) -> Callable[..., GotenbergClient]:
    """Return the factory of the client sending through the scoped HTTP client named."""

    def gotenberg_client(http_client: HttpClientInterface) -> GotenbergClient:
        return GotenbergClient(http_client)

    gotenberg_client.__annotations__ = {
        "http_client": Annotated[HttpClientInterface, Target(http_client_name)],
        "return": GotenbergClient,
    }
    return named_factory(gotenberg_client, "gotenberg_client")


def missing_gotenberg_client_factory(http_client_name: str) -> Callable[[], GotenbergClient]:
    """Return the factory of a client the scoped HTTP client named is missing for.

    The container builds and boots without it, and nothing is sent: asking for the client —
    or for anything made from it — fails, naming the client and the variable that sets it.
    No other HTTP client stands in, since it would take every document to a host of its own.
    """

    def gotenberg_client() -> GotenbergClient:
        raise GotenbergRuntimeError(
            f'There is no scoped HTTP client "{http_client_name}" for Gotenberg to be reached '
            "through: configure it with the URL of the Gotenberg server as its base_uri. In an "
            'application that is the base_uri of the "gotenberg" scoped HTTP client — or of the '
            'one the gotenberg configuration names in "http_client" — which the GOTENBERG_DSN '
            "environment variable sets."
        )

    return named_factory(gotenberg_client, "gotenberg_client")


def checked_version_fetcher(
    version: str | None,
    gotenberg_client: GotenbergClientInterface,
    logger: LoggerInterface | None,
) -> CheckedVersionFetcher:
    """Build the version check: of the configured version, else of the one the server reports.

    Args:
        version: The configured version, read; ``None`` asks the server.
        gotenberg_client: Asks the server its version when none is configured.
        logger: Where a server older than the pinned release is reported; ``None`` without
            the logging bundle.
    """
    version_fetcher = (
        HttpVersionFetcher(gotenberg_client)
        if version is None
        else StaticVersionFetcher(Version.parse(version))
    )
    return CheckedVersionFetcher(version_fetcher, logger)


# What the container hands the logger is the channel's; ``LoggerInterface | None``, as the
# signature reads, would not say which. The bundle gives ``None`` without the logging bundle.
checked_version_fetcher.__annotations__ = {
    "version": str | None,
    "gotenberg_client": GotenbergClientInterface,
    "logger": _CHANNEL_LOGGER,
    "return": CheckedVersionFetcher,
}


def webhook_factory(name: str) -> Callable[[WebhookConfig], WebhookConfiguration]:
    """Return the factory of the webhook configured under ``name``, given as an argument.

    The configuration is the definition's own argument, so the variables it reads from the
    environment are read when this webhook is built — the first time a builder sends to it —
    and only this webhook's. It is registered under :class:`WebhookConfiguration`, qualified
    by its name.
    """

    def webhook(webhook_config: WebhookConfig) -> WebhookConfiguration:
        return webhook_config.to_webhook_configuration()

    return named_factory(webhook, f"gotenberg_webhook_{name}")


def webhook_configuration_registry(
    webhooks: ServiceLocator[WebhookConfiguration],
) -> LazyWebhookConfigurationRegistry:
    """Build the registry of the configured webhooks; none of them is read yet."""
    return LazyWebhookConfigurationRegistry(webhooks)


def asset_base_dir_formatter(
    assets_directory: tuple[str, ...], project_dir: str
) -> AssetBaseDirFormatter:
    """Build what finds an asset in the configured directories; nothing is read yet.

    Args:
        assets_directory: The configured asset directories, read.
        project_dir: The project directory, which a relative asset directory is read from.
    """
    return AssetBaseDirFormatter(project_dir, assets_directory)


def builder_configurator(default_options: DefaultOptionsConfig) -> BuilderConfigurator:
    """Build what sets the configured defaults, read, on each new builder."""
    return BuilderConfigurator(builder_defaults(default_options))


def facade_factory[FacadeT: (GotenbergPdf, GotenbergScreenshot)](
    facade_class: type[FacadeT], *, templated: bool
) -> Callable[..., FacadeT]:
    """Return the factory of ``facade_class``, made from the services every builder shares.

    Args:
        facade_class: The facade the factory builds.
        templated: Whether the jinja bundle is active, so a page may be given as a template.
            Without it, the factory is handed ``None`` instead of a renderer.
    """

    def facade(  # noqa: PLR0913, PLR0917 — every service a builder is made from
        gotenberg_client: GotenbergClientInterface,
        version_fetcher: CheckedVersionFetcher,
        webhook_configuration_registry: WebhookConfigurationRegistryInterface,
        asset_base_dir_formatter: AssetBaseDirFormatter,
        builder_configurator: BuilderConfigurator,
        template_renderer: TemplateRendererInterface | None,
        logger: LoggerInterface | None,
    ) -> FacadeT:
        return facade_class(
            gotenberg_client,
            version_fetcher,
            webhook_configuration_registry,
            asset_base_dir_formatter,
            template_renderer,
            builder_configurator,
            logger,
        )

    annotations: dict[str, object] = {
        "gotenberg_client": GotenbergClientInterface,
        "version_fetcher": CheckedVersionFetcher,
        "webhook_configuration_registry": WebhookConfigurationRegistryInterface,
        "asset_base_dir_formatter": AssetBaseDirFormatter,
        "builder_configurator": BuilderConfigurator,
        "logger": _CHANNEL_LOGGER,
        "return": facade_class,
    }
    if templated:
        # xtr-jinja is optional: a page is rendered only while the jinja bundle is active,
        # which proves it installed.
        from xtr_jinja import TemplateRendererInterface  # noqa: PLC0415

        annotations["template_renderer"] = TemplateRendererInterface
    facade.__annotations__ = annotations
    # gotenberg_pdf, gotenberg_screenshot: the name the container reports the factory under.
    service_name = f"gotenberg_{facade_class.__name__.removeprefix('Gotenberg').lower()}"
    return named_factory(facade, service_name)


def gotenberg(
    gotenberg_pdf: GotenbergPdfInterface,
    gotenberg_screenshot: GotenbergScreenshotInterface,
    gotenberg_client: GotenbergClientInterface,
) -> Gotenberg:
    """Build what an application reaches Gotenberg through."""
    return Gotenberg(gotenberg_pdf, gotenberg_screenshot, gotenberg_client)

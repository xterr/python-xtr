"""The services a facade makes its builders from, each one of its own so a test tells them apart."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Final, final

from xtr_jinja import TemplateRenderer

from tests.support.behavior_builder import BILLING
from tests.support.recording_client import RecordingClient
from tests.support.recording_logger import RecordingLogger
from tests.unit.builder.behavior.chromium.chromium_builder import template_renderer
from xtr_gotenberg import GotenbergPdf, GotenbergScreenshot
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

__all__ = ["NO_DEFAULTS", "FacadeServices"]

NO_DEFAULTS: Final = BuilderConfigurator({})
"""A configurator with no default configured for any builder."""


def _version_fetcher() -> CheckedVersionFetcher:
    return CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED))


def _webhook_configuration_registry() -> WebhookConfigurationRegistry:
    return WebhookConfigurationRegistry({"billing": BILLING})


def _asset_base_dir_formatter() -> AssetBaseDirFormatter:
    return AssetBaseDirFormatter(Path(), ())


@final
@dataclass(frozen=True, slots=True)
class FacadeServices:
    """A new instance of each service a facade takes, so a builder's are told by identity."""

    client: RecordingClient = field(default_factory=RecordingClient)
    version_fetcher: CheckedVersionFetcher = field(default_factory=_version_fetcher)
    webhook_configuration_registry: WebhookConfigurationRegistry = field(
        default_factory=_webhook_configuration_registry
    )
    asset_base_dir_formatter: AssetBaseDirFormatter = field(
        default_factory=_asset_base_dir_formatter
    )
    template_renderer: TemplateRenderer = field(default_factory=template_renderer)
    logger: RecordingLogger = field(default_factory=RecordingLogger)

    def gotenberg_pdf(
        self, builder_configurator: BuilderConfigurator = NO_DEFAULTS
    ) -> GotenbergPdf:
        """Return a PDF facade made from these services and ``builder_configurator``."""
        return GotenbergPdf(
            self.client,
            self.version_fetcher,
            self.webhook_configuration_registry,
            self.asset_base_dir_formatter,
            self.template_renderer,
            builder_configurator,
            self.logger,
        )

    def gotenberg_screenshot(
        self, builder_configurator: BuilderConfigurator = NO_DEFAULTS
    ) -> GotenbergScreenshot:
        """Return a screenshot facade made from these services and ``builder_configurator``."""
        return GotenbergScreenshot(
            self.client,
            self.version_fetcher,
            self.webhook_configuration_registry,
            self.asset_base_dir_formatter,
            self.template_renderer,
            builder_configurator,
            self.logger,
        )

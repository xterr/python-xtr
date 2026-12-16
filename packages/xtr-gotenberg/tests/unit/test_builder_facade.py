from __future__ import annotations

import json

from tests.support.facade_services import NO_DEFAULTS, FacadeServices
from xtr_gotenberg._builder_facade import BuilderFacade
from xtr_gotenberg.builder.pdf import HtmlPdfBuilder, InfoPdfBuilder, MergePdfBuilder
from xtr_gotenberg.configurator import BuilderConfigurator
from xtr_gotenberg.value_object import DownloadFrom

_DOWNLOAD = DownloadFrom("https://example.com/a.pdf")


def _facade(
    services: FacadeServices, builder_configurator: BuilderConfigurator = NO_DEFAULTS
) -> BuilderFacade:
    return BuilderFacade(
        services.client,
        services.version_fetcher,
        services.webhook_configuration_registry,
        services.asset_base_dir_formatter,
        services.template_renderer,
        builder_configurator,
        services.logger,
    )


def test_a_builder_rendering_parts_is_made_from_every_service() -> None:
    services = FacadeServices()

    builder = _facade(services)._content_builder(HtmlPdfBuilder)

    assert (
        builder._client,
        builder._version_fetcher,
        builder._webhook_configuration_registry,
        builder._asset_base_dir_formatter,
        builder._template_renderer,
        builder._logger,
    ) == (
        services.client,
        services.version_fetcher,
        services.webhook_configuration_registry,
        services.asset_base_dir_formatter,
        services.template_renderer,
        services.logger,
    )


def test_a_builder_taking_a_webhook_is_made_from_the_services_it_takes() -> None:
    services = FacadeServices()

    builder = _facade(services)._webhook_builder(MergePdfBuilder)

    assert (
        builder._client,
        builder._version_fetcher,
        builder._webhook_configuration_registry,
        builder._logger,
    ) == (
        services.client,
        services.version_fetcher,
        services.webhook_configuration_registry,
        services.logger,
    )


def test_a_read_builder_is_made_from_the_services_it_takes() -> None:
    services = FacadeServices()

    builder = _facade(services)._read_builder(InfoPdfBuilder)

    assert (builder._client, builder._version_fetcher, builder._logger) == (
        services.client,
        services.version_fetcher,
        services.logger,
    )


def test_a_builder_rendering_parts_takes_the_defaults_configured_for_its_class() -> None:
    facade = _facade(FacadeServices(), BuilderConfigurator({HtmlPdfBuilder: {"landscape": True}}))

    builder = facade._content_builder(HtmlPdfBuilder)

    assert builder.build_payload().body == {"landscape": "true"}


def test_a_builder_taking_a_webhook_takes_the_defaults_configured_for_its_class() -> None:
    facade = _facade(
        FacadeServices(), BuilderConfigurator({MergePdfBuilder: {"drop_signatures": True}})
    )

    builder = facade._webhook_builder(MergePdfBuilder)

    assert builder.build_payload().body == {"dropSignatures": "true"}


def test_a_read_builder_takes_the_defaults_configured_for_its_class() -> None:
    facade = _facade(
        FacadeServices(), BuilderConfigurator({InfoPdfBuilder: {"download_from": (_DOWNLOAD,)}})
    )

    builder = facade._read_builder(InfoPdfBuilder)

    assert json.loads(str(builder.build_payload().body["downloadFrom"])) == [_DOWNLOAD.to_json()]

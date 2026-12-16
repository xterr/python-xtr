from __future__ import annotations

import pytest
from xtr_dependency_injection import env

from xtr_gotenberg.bundle import (
    DefaultOptionsConfig,
    GotenbergConfig,
    HtmlPdfOptionsConfig,
    InfoPdfOptionsConfig,
    PdfDefaultOptionsConfig,
    ScreenshotDefaultOptionsConfig,
    UrlScreenshotOptionsConfig,
    WebhookConfig,
)
from xtr_gotenberg.exception import (
    LogicError,
    VersionCompatibilityError,
    WebhookConfigurationError,
)

_BILLING = WebhookConfig("https://hooks.example.com/file", "https://hooks.example.com/events")


def test_with_nothing_configured_it_reaches_gotenberg_through_its_scoped_client() -> None:
    config = GotenbergConfig()

    assert (config.http_client, config.version, dict(config.webhooks)) == ("gotenberg", None, {})


def test_with_nothing_configured_assets_are_read_from_the_project_s_assets_directory() -> None:
    assert GotenbergConfig().assets_directory == ("%kernel.project_dir%/assets",)


def test_with_nothing_configured_no_builder_has_a_default() -> None:
    assert GotenbergConfig().default_options == DefaultOptionsConfig()


def test_a_client_without_a_name_is_refused() -> None:
    with pytest.raises(LogicError, match="http_client must name"):
        _ = GotenbergConfig(http_client="")


def test_the_version_of_the_server_may_be_given() -> None:
    assert GotenbergConfig(version="9.14.0").version == "9.14.0"


def test_a_version_gotenberg_never_had_is_refused() -> None:
    with pytest.raises(VersionCompatibilityError, match="'nine' is not a Gotenberg version"):
        _ = GotenbergConfig(version="nine")


def test_a_version_read_from_the_environment_later_is_checked_once_read() -> None:
    assert GotenbergConfig(version=env("GOTENBERG_VERSION")).version == env("GOTENBERG_VERSION")


def test_the_default_webhook_may_name_a_configured_one() -> None:
    config = GotenbergConfig(
        webhooks={"billing": _BILLING}, default_options=DefaultOptionsConfig(webhook="billing")
    )

    assert config.default_options.webhook == "billing"


def test_a_default_webhook_no_webhook_is_configured_under_is_refused_naming_both() -> None:
    with pytest.raises(
        WebhookConfigurationError,
        match=r"'archive', named by default_options\.webhook; the configured ones: 'billing'",
    ):
        _ = GotenbergConfig(
            webhooks={"billing": _BILLING}, default_options=DefaultOptionsConfig(webhook="archive")
        )


def test_a_builder_s_webhook_no_webhook_is_configured_under_is_refused_naming_its_builder() -> None:
    options = DefaultOptionsConfig(
        screenshot=ScreenshotDefaultOptionsConfig(
            url=UrlScreenshotOptionsConfig(webhook_configuration="archive")
        )
    )

    with pytest.raises(
        WebhookConfigurationError,
        match="'archive', named by the defaults of UrlScreenshotBuilder; the configured ones: none",
    ):
        _ = GotenbergConfig(default_options=options)


def test_a_builder_s_own_configured_webhook_is_taken() -> None:
    options = DefaultOptionsConfig(
        pdf=PdfDefaultOptionsConfig(html=HtmlPdfOptionsConfig(webhook_configuration="billing"))
    )

    config = GotenbergConfig(webhooks={"billing": _BILLING}, default_options=options)

    assert config.default_options.pdf.html.webhook_configuration == "billing"


def test_a_webhook_name_read_from_the_environment_later_is_checked_once_read() -> None:
    options = DefaultOptionsConfig(webhook=env("GOTENBERG_WEBHOOK"))

    assert GotenbergConfig(default_options=options).default_options == options


def test_defaults_of_a_builder_taking_no_webhook_are_no_concern_of_the_webhooks() -> None:
    options = DefaultOptionsConfig(
        pdf=PdfDefaultOptionsConfig(info=InfoPdfOptionsConfig(download_from=()))
    )

    assert GotenbergConfig(default_options=options).default_options == options

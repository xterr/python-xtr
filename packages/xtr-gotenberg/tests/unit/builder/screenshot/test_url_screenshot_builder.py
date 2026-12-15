from __future__ import annotations

import re
from typing import Final

import pytest

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.screenshot.url_screenshot_builder import UrlScreenshotBuilder
from xtr_gotenberg.enumeration import ConsoleMessageType, EmulatedMediaType, ScreenshotFormat
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import Cookie, DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistry

pytestmark = pytest.mark.anyio

_ROUTE: Final = "/forms/chromium/screenshot/url"
_PAGE: Final = "https://app.example.com/dashboard"
_BILLING: Final = WebhookConfiguration(
    "https://billing.example.com/file", "https://billing.example.com/events"
)


def _builder(client: RecordingClient | None = None) -> UrlScreenshotBuilder:
    return UrlScreenshotBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": _BILLING}),
    )


CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments={
        "cookies": (Cookie("session", "s3cret", "app.example.com"),),
        "extra_http_headers": ({"X-Token": "abc"},),
        "emulated_media_features": ({"prefers-color-scheme": "dark"},),
        "wait_delay": ("2s",),
        "download_from": (DownloadFrom("https://files.example.com/logo.png"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={"url": lambda builder: builder.url(_PAGE)},
)


def _every_option(builder: UrlScreenshotBuilder) -> UrlScreenshotBuilder:
    """Set every option the builder has, each to a value other than Gotenberg's own."""
    return (
        builder.url(_PAGE)
        .download_from(DownloadFrom("https://files.example.com/logo.png"))
        .cookies(Cookie("session", "s3cret", "app.example.com"))
        .extra_http_headers({"X-Token": "abc"})
        .user_agent("Capture/1.0")
        .emulated_media_type(EmulatedMediaType.PRINT)
        .emulated_media_features({"prefers-color-scheme": "dark"})
        .fail_on_http_status_codes(404)
        .fail_on_resource_http_status_codes(500)
        .ignore_resource_http_status_domains("sentry-cdn.com")
        .fail_on_resource_loading_failed()
        .ignore_resource_loading_failed_domains("sentry.io")
        .fail_on_console_exceptions()
        .fail_on_console_message_types(ConsoleMessageType.ERROR)
        .skip_network_idle_event(skip=False)
        .skip_network_almost_idle_event(skip=False)
        .wait_delay("500ms")
        .wait_for_expression("window.ready")
        .wait_for_selector("#done")
        .wait_for_window_status("ready")
        .width(1280)
        .height(720)
        .clip()
        .selector("#chart")
        .format(ScreenshotFormat.JPEG)
        .quality(80)
        .omit_background()
        .optimize_for_speed()
        .device_scale_factor(2)
    )


async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_its_setters_write_every_field_the_route_reads_but_archives() -> None:
    body = _every_option(_builder()).build_payload().body

    assert set(body) == set(table_route(_ROUTE).fields) - {"archives"}


def test_every_option_at_once_is_what_the_route_reads() -> None:
    CONTRACT.assert_payload(_every_option(_builder()).build_payload())


async def test_generate_sends_the_url_and_its_options_to_the_screenshot_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).url(_PAGE).format(ScreenshotFormat.WEBP).generate()

    assert client.calls == [
        ("forms/chromium/screenshot/url", Payload({"url": _PAGE, "format": "webp"}, {}))
    ]


def test_a_url_given_again_takes_the_place_of_the_one_given_before() -> None:
    builder = _builder().url("https://app.example.com/old").url(_PAGE)

    assert builder.build_payload().body == {"url": _PAGE}


@pytest.mark.parametrize(
    "url",
    [
        "",
        "app.example.com/dashboard",
        "file:///etc/passwd",
        "ftp://files.example.com/a",
        "https://",
    ],
)
def test_a_url_chromium_cannot_open_from_gotenberg_is_refused_naming_it(url: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=re.escape(repr(url))):
        _ = _builder().url(url)


async def test_a_request_without_a_url_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"url\(\)"):
        _ = await _builder(client).format(ScreenshotFormat.PNG).generate()

    assert client.calls == []


@pytest.mark.parametrize(
    "setter",
    ["stages", "header", "footer", "content", "content_raw", "content_file", "assets", "add_asset"],
)
def test_it_has_no_setter_for_what_a_url_screenshot_does_not_take(setter: str) -> None:
    assert not hasattr(_builder(), setter)

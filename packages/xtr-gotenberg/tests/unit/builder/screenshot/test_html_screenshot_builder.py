from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from tests.unit.builder.behavior.chromium.chromium_builder import RENDERER
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.screenshot.html_screenshot_builder import HtmlScreenshotBuilder
from xtr_gotenberg.enumeration import ConsoleMessageType, EmulatedMediaType, ScreenshotFormat
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.value_object import Cookie, DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistry

pytestmark = pytest.mark.anyio

_ROUTE: Final = "/forms/chromium/screenshot/html"
_TEMPLATES: Final = Path(__file__).resolve().parents[3] / "fixtures" / "templates"
_BILLING: Final = WebhookConfiguration(
    "https://billing.example.com/file", "https://billing.example.com/events"
)


def _builder(client: RecordingClient | None = None) -> HtmlScreenshotBuilder:
    return HtmlScreenshotBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": _BILLING}),
        AssetBaseDirFormatter(Path(), [_TEMPLATES]),
        RENDERER,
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
    required_field_setters={"files": lambda builder: builder.content_raw("<p>Hello</p>")},
)


def _every_option(builder: HtmlScreenshotBuilder) -> HtmlScreenshotBuilder:
    """Set every option the builder has, each to a value other than Gotenberg's own."""
    return (
        builder.content("page.html.j2", {"title": "Dashboard"})
        .assets("chromium_page.html")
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


async def test_its_setters_write_every_field_the_route_reads_but_archives() -> None:
    builder = _every_option(_builder())
    await builder._prepare()

    assert set(builder.build_payload().body) == set(table_route(_ROUTE).fields) - {"archives"}


async def test_every_option_at_once_is_what_the_route_reads() -> None:
    builder = _every_option(_builder())
    await builder._prepare()

    CONTRACT.assert_payload(builder.build_payload())


async def test_generate_sends_the_page_and_its_options_to_the_screenshot_route() -> None:
    client = RecordingClient()
    builder = _builder(client).content_raw("<p>Hello</p>").format(ScreenshotFormat.WEBP)

    _ = await builder.width(1024).generate()

    assert client.calls == [
        (
            "forms/chromium/screenshot/html",
            Payload(
                {
                    "files": (MultipartFile(b"<p>Hello</p>", "index.html"),),
                    "format": "webp",
                    "width": "1024",
                },
                {},
            ),
        )
    ]


async def test_the_screenshot_comes_back_as_the_image_gotenberg_made() -> None:
    client = RecordingClient()
    client.response = streamed(b"RIFF\x1a\x00\x00\x00WEBPVP8 ", {"Content-Type": "image/webp"})
    builder = _builder(client).content_raw("<p>Hello</p>").format(ScreenshotFormat.WEBP)

    result = await builder.generate()

    assert result.get_content_type() == "image/webp"


async def test_a_page_given_as_a_template_is_rendered_before_it_is_sent() -> None:
    client = RecordingClient()

    _ = await _builder(client).content("page.html.j2", {"title": "Dashboard"}).generate()

    [(_, payload)] = client.calls
    assert payload.body["files"] == (MultipartFile(b"<h1>Dashboard</h1>", "index.html"),)


async def test_a_request_without_a_page_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"content\(\)"):
        _ = await _builder(client).format(ScreenshotFormat.PNG).generate()

    assert client.calls == []


@pytest.mark.parametrize(
    "setter", ["stages", "header", "header_raw", "header_file", "footer", "footer_raw"]
)
def test_it_has_no_setter_for_what_a_screenshot_does_not_take(setter: str) -> None:
    assert not hasattr(_builder(), setter)

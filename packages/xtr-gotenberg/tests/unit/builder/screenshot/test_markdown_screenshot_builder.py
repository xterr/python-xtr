from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.unit.builder.behavior.chromium.chromium_builder import RENDERER
from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.screenshot.markdown_screenshot_builder import (
    MarkdownScreenshotBuilder,
)
from xtr_gotenberg.enumeration import ConsoleMessageType, EmulatedMediaType, ScreenshotFormat
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.value_object import Cookie, DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistry

pytestmark = pytest.mark.anyio

_ROUTE: Final = "/forms/chromium/screenshot/markdown"
_WRAPPER: Final = '<html><body>{{ toHTML "notes.md" }}</body></html>'
_BILLING: Final = WebhookConfiguration(
    "https://billing.example.com/file", "https://billing.example.com/events"
)


def _builder(
    assets_directory: Path, client: RecordingClient | None = None
) -> MarkdownScreenshotBuilder:
    return MarkdownScreenshotBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": _BILLING}),
        AssetBaseDirFormatter(Path(), [assets_directory]),
        RENDERER,
    )


def _markdown(tmp_path: Path, *names: str) -> MarkdownScreenshotBuilder:
    """A builder finding files in ``tmp_path``, each of ``names`` a file there."""
    for name in names:
        file = tmp_path / name
        file.parent.mkdir(parents=True, exist_ok=True)
        _ = file.write_text(f"# {name}", encoding="utf-8")
    return _builder(tmp_path)


def _contract(tmp_path: Path) -> BuilderContract[MarkdownScreenshotBuilder]:
    _ = _markdown(tmp_path, "notes.md")
    return BuilderContract(
        _ROUTE,
        lambda: _builder(tmp_path),
        node_arguments={
            "cookies": (Cookie("session", "s3cret", "app.example.com"),),
            "extra_http_headers": ({"X-Token": "abc"},),
            "emulated_media_features": ({"prefers-color-scheme": "dark"},),
            "wait_delay": ("2s",),
            "download_from": (DownloadFrom("https://files.example.com/more.md"),),
            "webhook_configuration": ("billing",),
        },
        required_field_setters={
            "files": lambda builder: builder.content_raw(_WRAPPER).files("notes.md")
        },
    )


def _every_option(builder: MarkdownScreenshotBuilder) -> MarkdownScreenshotBuilder:
    """Set every option the builder has, each to a value other than Gotenberg's own."""
    return (
        builder.content_raw(_WRAPPER)
        .files("notes.md")
        .assets("logo.png")
        .download_from(DownloadFrom("https://files.example.com/more.md"))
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


async def test_it_meets_its_route(tmp_path: Path) -> None:
    await _contract(tmp_path).assert_all()


def test_its_setters_write_every_field_the_route_reads_but_archives(tmp_path: Path) -> None:
    body = _every_option(_markdown(tmp_path, "notes.md", "logo.png")).build_payload().body

    assert set(body) == set(table_route(_ROUTE).fields) - {"archives"}


def test_every_option_at_once_is_what_the_route_reads(tmp_path: Path) -> None:
    payload = _every_option(_markdown(tmp_path, "notes.md", "logo.png")).build_payload()

    _contract(tmp_path).assert_payload(payload)


async def test_generate_sends_the_page_its_markdown_and_its_options_to_the_screenshot_route(
    tmp_path: Path,
) -> None:
    client = RecordingClient()
    _ = _markdown(tmp_path, "notes.md")
    builder = _builder(tmp_path, client).content_raw(_WRAPPER).files("notes.md")

    _ = await builder.format(ScreenshotFormat.WEBP).generate()

    assert client.calls == [
        (
            "forms/chromium/screenshot/markdown",
            Payload(
                {
                    "files": (
                        MultipartFile(_WRAPPER.encode(), "index.html"),
                        MultipartFile(tmp_path / "notes.md", "notes.md"),
                    ),
                    "format": "webp",
                },
                {},
            ),
        )
    ]


async def test_a_page_given_as_a_template_is_rendered_before_it_is_sent(tmp_path: Path) -> None:
    client = RecordingClient()
    _ = _markdown(tmp_path, "notes.md")
    builder = _builder(tmp_path, client).content("page.html.j2", {"title": "Notes"})

    _ = await builder.files("notes.md").generate()

    [(_, payload)] = client.calls
    assert payload.body["files"] == (
        MultipartFile(b"<h1>Notes</h1>", "index.html"),
        MultipartFile(tmp_path / "notes.md", "notes.md"),
    )


async def test_a_request_without_a_page_is_refused_before_anything_is_sent(tmp_path: Path) -> None:
    client = RecordingClient()
    _ = _markdown(tmp_path, "notes.md")

    with pytest.raises(MissingRequiredFieldError, match=r"content\(\)"):
        _ = await _builder(tmp_path, client).files("notes.md").generate()

    assert client.calls == []


async def test_a_request_without_markdown_is_refused_before_anything_is_sent(
    tmp_path: Path,
) -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"files\(\)"):
        _ = await _builder(tmp_path, client).content_raw(_WRAPPER).generate()

    assert client.calls == []


def test_a_downloaded_markdown_file_stands_for_an_uploaded_one(tmp_path: Path) -> None:
    builder = (
        _builder(tmp_path)
        .content_raw(_WRAPPER)
        .download_from(DownloadFrom("https://files.example.com/notes.md"))
    )

    builder._validate()


@pytest.mark.parametrize("setter", ["stages", "header", "header_raw", "footer", "footer_file"])
def test_it_has_no_setter_for_what_a_screenshot_does_not_take(tmp_path: Path, setter: str) -> None:
    assert not hasattr(_builder(tmp_path), setter)

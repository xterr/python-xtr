"""The chromium behaviours, mixed into one builder, send what the chromium HTML route reads."""

from __future__ import annotations

from pathlib import Path
from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.unit.builder.behavior.chromium.chromium_builder import ChromiumBuilder, chromium_builder
from xtr_gotenberg.enumeration import ConsoleMessageType, CookieSameSite, EmulatedMediaType
from xtr_gotenberg.stage import StampPdfStage
from xtr_gotenberg.value_object import Cookie

_TEMPLATES: Final = Path(__file__).resolve().parents[4] / "fixtures" / "templates"

CONTRACT: Final = BuilderContract[ChromiumBuilder](
    "/forms/chromium/convert/html",
    chromium_builder,
    node_arguments={
        "cookies": (Cookie("session", "s3cret", "app.example.com"),),
        "extra_http_headers": ({"X-Token": "abc"},),
        "emulated_media_features": ({"prefers-color-scheme": "dark"},),
        "wait_delay": ("2s",),
        "header": ("header.html.j2",),
        "footer": ("footer.html.j2",),
    },
    required_field_setters={"files": lambda builder: builder.content("page.html.j2")},
)


@pytest.mark.anyio
async def test_it_meets_the_chromium_html_route() -> None:
    await CONTRACT.assert_all()


@pytest.mark.anyio
async def test_everything_it_sends_at_once_is_what_the_route_reads() -> None:
    builder = (
        chromium_builder(assets_directory=_TEMPLATES)
        .content("page.html.j2", {"title": "Invoice"})
        .header("header.html.j2")
        .footer_file("chromium_page.html")
        .assets("chromium_invoice.html.j2")
        .cookies(Cookie("session", "s3cret", "example.com", same_site=CookieSameSite.STRICT))
        .extra_http_headers({"X-Token": "abc"})
        .user_agent("Printer/1.0")
        .emulated_media_type(EmulatedMediaType.SCREEN)
        .emulated_media_features({"prefers-color-scheme": "dark"})
        .fail_on_http_status_codes(404)
        .fail_on_resource_http_status_codes(499, 599)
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
        .stages(StampPdfStage(MultipartFile(b"%PDF", "letterhead.pdf")))
    )
    await builder._prepare()

    CONTRACT.assert_payload(builder.build_payload())

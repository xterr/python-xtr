"""What the tests of the three chromium PDF builders share: their setup and their options.

The HTML, URL and Markdown routes read the same options; each builder's tests set them all
through :func:`give_every_shared_option`, and check its configuration nodes with
:data:`NODE_ARGUMENTS`.
"""

from __future__ import annotations

from pathlib import Path
from typing import TYPE_CHECKING, Final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.asset import AssetBaseDirFormatter
from xtr_gotenberg.enumeration import ConsoleMessageType, EmulatedMediaType, PaperSize
from xtr_gotenberg.stage import StampPdfStage
from xtr_gotenberg.value_object import Cookie, DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistry

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_gotenberg.builder.pdf.html_pdf_builder import HtmlPdfBuilder
    from xtr_gotenberg.builder.pdf.markdown_pdf_builder import MarkdownPdfBuilder
    from xtr_gotenberg.builder.pdf.url_pdf_builder import UrlPdfBuilder

__all__ = [
    "NODE_ARGUMENTS",
    "TEMPLATES",
    "asset_base_dir_formatter",
    "give_every_shared_option",
    "version_fetcher",
    "webhook_configuration_registry",
]

TEMPLATES: Final = Path(__file__).resolve().parents[3] / "fixtures" / "templates"
"""The directory the builders find the files named by a relative path in."""

NODE_ARGUMENTS: Final[Mapping[str, tuple[object, ...]]] = {
    "cookies": (Cookie("session", "s3cret", "app.example.com"),),
    "extra_http_headers": ({"X-Token": "abc"},),
    "emulated_media_features": ({"prefers-color-scheme": "dark"},),
    "wait_delay": ("2s",),
    "header": ("header.html.j2",),
    "footer": ("footer.html.j2",),
    "download_from": (DownloadFrom("https://files.example.com/page.html"),),
    "webhook_configuration": ("billing",),
    "paper_width": ("210mm",),
    "paper_height": ("297mm",),
    "margin_top": ("1cm",),
    "margin_bottom": ("1cm",),
    "margin_left": ("1cm",),
    "margin_right": ("1cm",),
}
"""The arguments of each configuration node the builder contract has no sample for."""


def version_fetcher() -> CheckedVersionFetcher:
    """A fetcher of a server at the pinned release."""
    return CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED))


def webhook_configuration_registry() -> WebhookConfigurationRegistry:
    """The webhooks an application configured: ``billing``."""
    return WebhookConfigurationRegistry(
        {
            "billing": WebhookConfiguration(
                "https://billing.example.com/file", "https://billing.example.com/events"
            )
        }
    )


def asset_base_dir_formatter() -> AssetBaseDirFormatter:
    """Finds a file named by a relative path in :data:`TEMPLATES`."""
    return AssetBaseDirFormatter(Path(), [TEMPLATES])


def give_every_shared_option(builder: HtmlPdfBuilder | UrlPdfBuilder | MarkdownPdfBuilder) -> None:
    """Set every option the three routes read, each to a value other than Gotenberg's own."""
    _ = (
        builder.header_raw("<p>head</p>")
        .footer_raw("<p>foot</p>")
        .assets("chromium_page.html")
        .cookies(Cookie("session", "s3cret", "example.com"))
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
        .paper_size(PaperSize.A4)
        .paper_width("21cm")
        .paper_height(11)
        .margins("1cm", "2cm", "1cm", "2cm")
        .landscape()
        .prefer_css_page_size()
        .scale(0.8)
        .print_background()
        .omit_background()
        .single_page()
        .native_pages("1-2")
        .native_bookmarks()
        .native_tagged_pdf()
        .stages(StampPdfStage(MultipartFile(b"%PDF", "letterhead.pdf")))
        .archives(("more.zip", b"PK"))
        .download_from(DownloadFrom("https://files.example.com/logo.png"))
    )

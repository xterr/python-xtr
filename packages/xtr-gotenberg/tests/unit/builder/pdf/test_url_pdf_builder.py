from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.unit.builder.behavior.chromium.chromium_builder import RENDERER
from tests.unit.builder.pdf.chromium_pdf_options import (
    NODE_ARGUMENTS,
    asset_base_dir_formatter,
    give_every_shared_option,
    version_fetcher,
    webhook_configuration_registry,
)
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.pdf.url_pdf_builder import UrlPdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

if TYPE_CHECKING:
    from xtr_jinja import TemplateRendererInterface

pytestmark = pytest.mark.anyio

_ROUTE: Final = "/forms/chromium/convert/url"
_URL: Final = "https://example.com/invoices/2026-042"


def _builder(
    client: RecordingClient | None = None,
    template_renderer: TemplateRendererInterface | None = RENDERER,
) -> UrlPdfBuilder:
    return UrlPdfBuilder(
        RecordingClient() if client is None else client,
        version_fetcher(),
        webhook_configuration_registry(),
        asset_base_dir_formatter(),
        template_renderer,
    )


CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments=NODE_ARGUMENTS,
    required_field_setters={"url": lambda builder: builder.url(_URL)},
)


def _every_option(builder: UrlPdfBuilder) -> UrlPdfBuilder:
    give_every_shared_option(builder)
    return builder.url(_URL)


async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_a_setter_writes_every_field_the_route_reads() -> None:
    payload = _every_option(_builder()).build_payload()

    assert set(payload.body) == set(table_route(_ROUTE).fields)


def test_every_field_is_written_the_way_the_route_reads_it() -> None:
    CONTRACT.assert_payload(_every_option(_builder()).build_payload())


@pytest.mark.parametrize("url", ["https://example.com/", "http://intranet:8080/report?id=1"])
def test_an_http_or_https_url_is_sent_as_the_page_to_print(url: str) -> None:
    assert _builder().url(url).build_payload().body == {"url": url}


@pytest.mark.parametrize(
    "url", ["file:///etc/passwd", "ftp://example.com/page.html", "example.com", "/invoice", ""]
)
def test_a_url_chromium_is_not_sent_to_is_refused_naming_it(url: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=repr(url)):
        _ = _builder().url(url)


def test_a_url_given_again_takes_the_place_of_the_first() -> None:
    builder = _builder().url("https://example.com/a").url("https://example.com/b")

    assert builder.build_payload().body == {"url": "https://example.com/b"}


async def test_generate_sends_the_url_and_the_header_to_the_url_route() -> None:
    client = RecordingClient()
    builder = _builder(client).url(_URL).header("header.html.j2", {"title": "Invoice"})

    _ = await builder.generate()

    assert client.calls == [
        (
            "forms/chromium/convert/url",
            Payload(
                {
                    "url": _URL,
                    "files": (MultipartFile(b"<header>Invoice</header>", "header.html"),),
                },
                {},
            ),
        )
    ]


async def test_a_request_without_a_url_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"url\(\)"):
        _ = await _builder(client).landscape().generate()

    assert client.calls == []


async def test_a_background_omitted_but_not_printed_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(InvalidBuilderConfigurationError, match=r"print_background\(\)"):
        _ = await _builder(client).url(_URL).omit_background().generate()

    assert client.calls == []


def test_the_page_comes_from_its_url_alone() -> None:
    assert not hasattr(UrlPdfBuilder, "content")

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from tests.unit.builder.behavior.chromium.chromium_builder import RENDERER
from tests.unit.builder.pdf.chromium_pdf_options import (
    NODE_ARGUMENTS,
    TEMPLATES,
    asset_base_dir_formatter,
    give_every_shared_option,
    version_fetcher,
    webhook_configuration_registry,
)
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.pdf.html_pdf_builder import HtmlPdfBuilder
from xtr_gotenberg.exception import (
    GotenbergRuntimeError,
    InvalidBuilderConfigurationError,
    MissingRequiredFieldError,
)
from xtr_gotenberg.value_object import DownloadFrom

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_jinja import TemplateRendererInterface

pytestmark = pytest.mark.anyio

_ROUTE: Final = "/forms/chromium/convert/html"
_PAGE: Final = MultipartFile(b"<h1>Invoice</h1>", "index.html")


def _builder(
    client: RecordingClient | None = None,
    template_renderer: TemplateRendererInterface | None = RENDERER,
) -> HtmlPdfBuilder:
    return HtmlPdfBuilder(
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
    required_field_setters={"files": lambda builder: builder.content("page.html.j2")},
)

_PAGE_STAND_INS: Final[Mapping[str, Callable[[HtmlPdfBuilder], HtmlPdfBuilder]]] = {
    "a download": lambda builder: builder.download_from(
        DownloadFrom("https://files.example.com/index.html")
    ),
    "an archive": lambda builder: builder.archives(("site.zip", b"PK")),
}
"""Each way of giving the page Gotenberg finds among the files, which the builder cannot see."""


def _every_option(builder: HtmlPdfBuilder) -> HtmlPdfBuilder:
    give_every_shared_option(builder)
    return builder.content_raw("<p>page</p>")


async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_a_setter_writes_every_field_the_route_reads() -> None:
    payload = _every_option(_builder()).build_payload()

    assert set(payload.body) == set(table_route(_ROUTE).fields)


def test_every_field_is_written_the_way_the_route_reads_it() -> None:
    CONTRACT.assert_payload(_every_option(_builder()).build_payload())


async def test_generate_sends_the_page_its_header_and_its_footer_to_the_html_route() -> None:
    client = RecordingClient()
    builder = (
        _builder(client)
        .content("page.html.j2", {"title": "Invoice"})
        .header_raw("<p>head</p>")
        .footer_raw("<p>foot</p>")
        .landscape()
    )

    _ = await builder.generate()

    assert client.calls == [
        (
            "forms/chromium/convert/html",
            Payload(
                {
                    "files": (
                        _PAGE,
                        MultipartFile(b"<p>head</p>", "header.html"),
                        MultipartFile(b"<p>foot</p>", "footer.html"),
                    ),
                    "landscape": "true",
                },
                {},
            ),
        )
    ]


async def test_a_request_without_a_page_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"content\(\)"):
        _ = await _builder(client).header_raw("<p>head</p>").generate()

    assert client.calls == []


@pytest.mark.parametrize("give", _PAGE_STAND_INS.values(), ids=list(_PAGE_STAND_INS))
def test_a_page_gotenberg_downloads_or_unpacks_stands_in_for_one_given(
    give: Callable[[HtmlPdfBuilder], HtmlPdfBuilder],
) -> None:
    give(_builder())._validate()


async def test_a_background_omitted_but_not_printed_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()
    builder = _builder(client).content_raw("<p>page</p>").omit_background()

    with pytest.raises(InvalidBuilderConfigurationError, match=r"print_background\(\)"):
        _ = await builder.generate()

    assert client.calls == []


def test_a_page_file_named_by_a_relative_path_is_found_in_the_asset_directories() -> None:
    builder = _builder().content_file("chromium_page.html")

    assert builder.build_payload().body == {
        "files": (MultipartFile(TEMPLATES / "chromium_page.html", "index.html"),)
    }


def test_a_builder_given_no_template_renderer_refuses_a_template_naming_xtr_jinja() -> None:
    with pytest.raises(GotenbergRuntimeError, match="xtr-jinja"):
        _ = _builder(template_renderer=None).content("page.html.j2")


async def test_generate_async_hands_the_document_to_the_named_webhook() -> None:
    client = RecordingClient()
    client.response = streamed(b"", status=204)

    _ = (
        await _builder(client)
        .content_raw("<p>page</p>")
        .webhook_configuration("billing")
        .generate_async()
    )

    [(_, payload)] = client.calls
    assert payload.headers == {
        "Gotenberg-Webhook-Url": "https://billing.example.com/file",
        "Gotenberg-Webhook-Events-Url": "https://billing.example.com/events",
    }

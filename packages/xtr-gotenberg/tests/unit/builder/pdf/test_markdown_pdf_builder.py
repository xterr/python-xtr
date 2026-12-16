from __future__ import annotations

from typing import TYPE_CHECKING, Final

import jinja2
import pytest
from xtr_http_client_contracts import MultipartFile
from xtr_jinja import TemplateRenderer

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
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
from xtr_gotenberg.builder.pdf.markdown_pdf_builder import MarkdownPdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_jinja import TemplateRendererInterface

pytestmark = pytest.mark.anyio

_ROUTE: Final = "/forms/chromium/convert/markdown"
_NOTES: Final = TEMPLATES / "chromium_notes.md"
_PAGE: Final = '<main>{{ toHTML "chromium_notes.md" }}</main>'


def _builder(
    client: RecordingClient | None = None,
    template_renderer: TemplateRendererInterface | None = RENDERER,
) -> MarkdownPdfBuilder:
    return MarkdownPdfBuilder(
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
    required_field_setters={"files": lambda builder: builder.content_raw(_PAGE).files(_NOTES)},
)

_MARKDOWN_STAND_INS: Final[Mapping[str, Callable[[MarkdownPdfBuilder], MarkdownPdfBuilder]]] = {
    "a download": lambda builder: builder.download_from(
        DownloadFrom("https://files.example.com/notes.md")
    ),
    "an archive": lambda builder: builder.archives(("notes.zip", b"PK")),
}
"""Each way of giving Markdown files Gotenberg finds among the files, which the builder cannot
see."""


def _every_option(builder: MarkdownPdfBuilder) -> MarkdownPdfBuilder:
    give_every_shared_option(builder)
    return builder.content_raw(_PAGE).files(_NOTES)


async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_a_setter_writes_every_field_the_route_reads() -> None:
    payload = _every_option(_builder()).build_payload()

    assert set(payload.body) == set(table_route(_ROUTE).fields)


def test_every_field_is_written_the_way_the_route_reads_it() -> None:
    CONTRACT.assert_payload(_every_option(_builder()).build_payload())


async def test_a_page_template_leaves_the_markdown_action_for_gotenberg() -> None:
    renderer = TemplateRenderer(
        jinja2.Environment(
            loader=jinja2.DictLoader(
                {"notes.html.j2": "<h1>{{ title }}</h1>{% raw %}" + _PAGE + "{% endraw %}"}
            ),
            enable_async=True,
            autoescape=True,
        )
    )
    client = RecordingClient()
    builder = _builder(client, renderer).content("notes.html.j2", {"title": "Release"})

    _ = await builder.files("chromium_notes.md").generate()

    assert client.calls == [
        (
            "forms/chromium/convert/markdown",
            Payload(
                {
                    "files": (
                        MultipartFile(("<h1>Release</h1>" + _PAGE).encode(), "index.html"),
                        MultipartFile(_NOTES, "chromium_notes.md"),
                    )
                },
                {},
            ),
        )
    ]


async def test_a_request_without_a_page_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"content\(\)"):
        _ = await _builder(client).files(_NOTES).generate()

    assert client.calls == []


async def test_a_request_without_markdown_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match=r"files\(\)"):
        _ = await _builder(client).content_raw(_PAGE).generate()

    assert client.calls == []


@pytest.mark.parametrize("give", _MARKDOWN_STAND_INS.values(), ids=list(_MARKDOWN_STAND_INS))
def test_markdown_gotenberg_downloads_or_unpacks_stands_in_for_files_given(
    give: Callable[[MarkdownPdfBuilder], MarkdownPdfBuilder],
) -> None:
    give(_builder().content_raw(_PAGE))._validate()


@pytest.mark.parametrize("give", _MARKDOWN_STAND_INS.values(), ids=list(_MARKDOWN_STAND_INS))
def test_a_page_is_needed_whatever_gives_the_markdown(
    give: Callable[[MarkdownPdfBuilder], MarkdownPdfBuilder],
) -> None:
    with pytest.raises(MissingRequiredFieldError, match=r"content\(\)"):
        give(_builder())._validate()


async def test_a_background_omitted_but_not_printed_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()
    builder = _builder(client).content_raw(_PAGE).files(_NOTES).omit_background()

    with pytest.raises(InvalidBuilderConfigurationError, match=r"print_background\(\)"):
        _ = await builder.generate()

    assert client.calls == []

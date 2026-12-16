from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.extract_text_pdf_builder import ExtractTextPdfBuilder
from xtr_gotenberg.enumeration import ExtractTextFormat
from xtr_gotenberg.processor import InMemoryProcessor
from xtr_gotenberg.stage import ExtractTextStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> ExtractTextPdfBuilder:
    return ExtractTextPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option() -> ExtractTextPdfBuilder:
    return (
        _builder()
        .pages("1-2")
        .format(ExtractTextFormat.MARKDOWN)
        .invisible()
        .artifacts(include=False)
        .annotations()
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/extract-text",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={"files": lambda builder: builder.files(_DOC)},
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_every_option_is_sent_under_the_field_gotenberg_reads() -> None:
    assert _every_option().build_payload().body == {
        "pages": "1-2",
        "format": "markdown",
        "invisible": "true",
        "artifacts": "false",
        "annotations": "true",
    }


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_option().build_payload().body)

    assert sent == set(table_route("/forms/pdf/extract-text").fields) - _FILE_FIELDS


def test_with_every_option_set_it_runs_the_stage_writing_out_the_text() -> None:
    assert _every_option()._stage() == ExtractTextStage(
        pages="1-2",
        format=ExtractTextFormat.MARKDOWN,
        invisible=True,
        artifacts=False,
        annotations=True,
    )


def test_the_format_and_the_text_to_add_are_configuration_nodes() -> None:
    options = set(stage_option_fields(ExtractTextStage))

    nodes = options & set(ExtractTextPdfBuilder.configuration_nodes())

    assert nodes == {"format", "invisible", "artifacts", "annotations"}


@pytest.mark.anyio
async def test_generate_sends_the_options_to_the_extract_text_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).format(ExtractTextFormat.TEXT).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/extract-text",
        {"files": (_DOC,), "format": "text"},
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("content_type", "file_name"),
    [
        ("text/plain; charset=utf-8", "doc.txt"),
        ("text/markdown; charset=utf-8", "doc.md"),
        ("application/zip", "texts.zip"),
    ],
)
async def test_the_text_comes_back_as_gotenberg_names_and_types_it(
    content_type: str, file_name: str
) -> None:
    client = RecordingClient()
    client.response = streamed(
        headers={
            "Content-Type": content_type,
            "Content-Disposition": f'attachment; filename="{file_name}"',
        }
    )

    result = await _builder(client).files(_DOC).generate()

    assert (result.get_content_type(), result.get_file_name()) == (content_type, file_name)


@pytest.mark.anyio
async def test_the_text_is_handed_to_the_processor_as_it_arrives() -> None:
    client = RecordingClient()
    client.response = streamed([b"# Annual ", b"report\n"], {"Content-Type": "text/markdown"})
    builder = _builder(client).files(_DOC).processor(InMemoryProcessor())

    result = await builder.generate()

    assert await result.process() == b"# Annual report\n"

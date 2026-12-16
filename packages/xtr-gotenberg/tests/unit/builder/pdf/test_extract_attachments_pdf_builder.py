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
from xtr_gotenberg.builder.pdf.extract_attachments_pdf_builder import ExtractAttachmentsPdfBuilder
from xtr_gotenberg.stage import ExtractAttachmentsStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> ExtractAttachmentsPdfBuilder:
    return ExtractAttachmentsPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/extract-attachments",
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


def test_the_name_of_the_one_file_to_write_out_is_sent_as_given() -> None:
    assert _builder().name("data.xml").build_payload().body == {"name": "data.xml"}


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_builder().name("data.xml").build_payload().body)

    assert sent == set(table_route("/forms/pdf/extract-attachments").fields) - _FILE_FIELDS


def test_with_every_option_set_it_runs_the_stage_writing_out_the_file() -> None:
    builder = _builder().name("data.xml")

    assert builder._stage() == ExtractAttachmentsStage(name="data.xml")


def test_the_name_is_no_configuration_node() -> None:
    options = set(stage_option_fields(ExtractAttachmentsStage))

    assert options & set(ExtractAttachmentsPdfBuilder.configuration_nodes()) == set()


@pytest.mark.anyio
async def test_generate_without_a_name_asks_for_every_embedded_file() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == ("forms/pdf/extract-attachments", {"files": (_DOC,)})


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("content_type", "file_name"),
    [
        ("text/xml; charset=utf-8", "doc_data.xml"),
        ("application/octet-stream", "doc_blob.bin"),
        ("application/zip", "attachments.zip"),
    ],
)
async def test_the_files_come_back_as_gotenberg_names_and_types_them(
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

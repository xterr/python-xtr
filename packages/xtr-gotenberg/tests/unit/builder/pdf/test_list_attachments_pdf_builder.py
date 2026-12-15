from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf.list_attachments_pdf_builder import ListAttachmentsPdfBuilder
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")


def _builder(client: RecordingClient | None = None) -> ListAttachmentsPdfBuilder:
    return ListAttachmentsPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/attachments",
    _builder,
    node_arguments={"download_from": (DownloadFrom("https://example.com/a.pdf"),)},
    required_field_setters={"files": lambda builder: builder.files(_DOC)},
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    builder = (
        _builder()
        .files(_DOC)
        .archives(MultipartFile(b"PK", "pdfs.zip"))
        .download_from(DownloadFrom("https://example.com/a.pdf"))
        .password("secret")
    )

    assert set(builder.build_payload().body) == set(table_route("/forms/pdf/attachments").fields)


@pytest.mark.anyio
async def test_the_attachments_of_each_pdf_are_handed_back_by_the_name_of_the_pdf() -> None:
    client = RecordingClient()
    client.response = streamed(
        b'{"doc.pdf":[{"name":"data.xml","mimeType":"text/xml"}]}',
        {"Content-Type": "application/json"},
    )

    result = await _builder(client).files(_DOC).generate()

    assert client.calls[0][0] == "forms/pdf/attachments"
    assert await result.json() == {"doc.pdf": [{"name": "data.xml", "mimeType": "text/xml"}]}

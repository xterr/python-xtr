from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf.read_form_pdf_builder import ReadFormPdfBuilder
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")


def _builder(client: RecordingClient | None = None) -> ReadFormPdfBuilder:
    return ReadFormPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/form",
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
        .pages("1-2")
    )

    assert set(builder.build_payload().body) == set(table_route("/forms/pdf/form").fields)


def test_the_pages_to_read_the_fields_of_are_sent_as_given() -> None:
    builder = _builder().pages("2-3,last")

    assert builder.build_payload().body == {"pages": "2-3,last"}


def test_the_pages_are_not_configurable_as_they_belong_to_one_document() -> None:
    assert "pages" not in ReadFormPdfBuilder.configuration_nodes()


@pytest.mark.anyio
async def test_the_form_fields_of_each_pdf_are_handed_back_by_the_name_of_the_pdf() -> None:
    client = RecordingClient()
    client.response = streamed(
        b'{"doc.pdf":[{"name":"email","type":"text","value":"a@example.com","page":1}]}',
        {"Content-Type": "application/json"},
    )

    result = await _builder(client).files(_DOC).pages("1").generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == ("forms/pdf/form", {"files": (_DOC,), "pages": "1"})
    assert await result.json() == {
        "doc.pdf": [{"name": "email", "type": "text", "value": "a@example.com", "page": 1}]
    }

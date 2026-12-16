from __future__ import annotations

from typing import Final, assert_type

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf.info_pdf_builder import InfoPdfBuilder
from xtr_gotenberg.result import GotenbergJsonResult
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FORM = MultipartFile(b"%PDF-form", "form.pdf")
_INFO = (
    b'{"doc.pdf":{"pages":3,"version":"1.7","encrypted":false,"tagged":true,"linearized":false,'
    b'"formFields":false,"signed":false},"form.pdf":{"pages":1,"version":"1.4","encrypted":false,'
    b'"tagged":false,"linearized":false,"formFields":true,"signed":false}}'
)


def _builder(client: RecordingClient | None = None) -> InfoPdfBuilder:
    return InfoPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/info",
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

    assert set(builder.build_payload().body) == set(table_route("/forms/pdf/info").fields)


@pytest.mark.anyio
async def test_the_info_found_in_each_pdf_is_handed_back_by_the_name_of_the_pdf() -> None:
    client = RecordingClient()
    client.response = streamed(_INFO, {"Content-Type": "application/json"})

    result = await _builder(client).files(_DOC, _FORM).generate()

    _ = assert_type(result, GotenbergJsonResult)
    assert client.calls[0][0] == "forms/pdf/info"
    assert await result.json() == {
        "doc.pdf": {
            "pages": 3,
            "version": "1.7",
            "encrypted": False,
            "tagged": True,
            "linearized": False,
            "formFields": False,
            "signed": False,
        },
        "form.pdf": {
            "pages": 1,
            "version": "1.4",
            "encrypted": False,
            "tagged": False,
            "linearized": False,
            "formFields": True,
            "signed": False,
        },
    }

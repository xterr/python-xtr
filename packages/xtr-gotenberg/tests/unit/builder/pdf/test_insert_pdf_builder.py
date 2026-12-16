from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder.pdf.insert_pdf_builder import InsertPdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from pathlib import Path

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_COVER = MultipartFile(b"%PDF-cover", "cover.pdf")


def _builder(client: RecordingClient | None = None) -> InsertPdfBuilder:
    return InsertPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/insert",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "source": lambda builder: builder.source(_COVER),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_source_is_named_by_its_upload_and_uploaded_under_files() -> None:
    builder = _builder().source(_COVER)

    assert builder.build_payload().body == {"source": "cover.pdf", "files": (_COVER,)}


def test_a_source_path_is_named_and_uploaded_by_its_last_segment(tmp_path: Path) -> None:
    path = tmp_path / "cover.pdf"
    _ = path.write_bytes(b"%PDF-cover")

    builder = _builder().source(path)

    assert builder.build_payload().body == {
        "source": "cover.pdf",
        "files": (MultipartFile(path, "cover.pdf"),),
    }


def test_a_source_path_given_as_text_is_named_and_uploaded_by_its_last_segment(
    tmp_path: Path,
) -> None:
    path = tmp_path / "cover.pdf"
    _ = path.write_bytes(b"%PDF-cover")

    builder = _builder().source(str(path))

    assert builder.build_payload().body == {
        "source": "cover.pdf",
        "files": (MultipartFile(path, "cover.pdf"),),
    }


def test_a_source_given_as_a_name_and_bytes_is_uploaded_as_such() -> None:
    builder = _builder().source(("annex.pdf", b"%PDF-annex"))

    assert builder.build_payload().body["files"] == (MultipartFile(b"%PDF-annex", "annex.pdf"),)


def test_the_source_keeps_its_name_when_the_pdfs_are_sorted_by_call() -> None:
    builder = _builder().files(_DOC).source(_COVER).sort_files_by_call()

    files = builder.build_payload().body["files"]

    assert isinstance(files, tuple)
    assert [file.filename for file in files] == ["000001-doc.pdf", "cover.pdf"]


def test_where_and_which_pages_are_sent_as_given() -> None:
    builder = _builder().at(2).source_pages("1-2")

    assert builder.build_payload().body == {"at": "2", "sourcePages": "1-2"}


def test_an_insertion_without_a_source_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC)

    with pytest.raises(MissingRequiredFieldError, match=r"source\(\)"):
        builder._validate()


def test_a_place_before_the_first_page_is_refused() -> None:
    builder = _builder().files(_DOC).source(_COVER).at(-1)

    with pytest.raises(InvalidBuilderConfigurationError, match="at must be 0"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_source_to_the_insert_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).source(_COVER).at(1).drop_signatures().generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/insert",
        {"files": (_DOC, _COVER), "source": "cover.pdf", "at": "1", "dropSignatures": "true"},
    )

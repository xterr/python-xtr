from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.attach_pdf_builder import AttachPdfBuilder
from xtr_gotenberg.enumeration import AttachmentRelationship
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import AttachStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from pathlib import Path

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_DATA = MultipartFile(b"<invoice/>", "factur-x.xml")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> AttachPdfBuilder:
    return AttachPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option() -> AttachPdfBuilder:
    return (
        _builder()
        .file(_DATA)
        .name("invoice.xml")
        .mime_type("text/xml")
        .relationship(AttachmentRelationship.DATA)
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/attach",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "file": lambda builder: builder.file(_DATA),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_every_option_is_sent_under_the_field_gotenberg_reads_the_file_uploaded() -> None:
    assert _every_option().build_payload().body == {
        "file": "factur-x.xml",
        "files": (_DATA,),
        "name": "invoice.xml",
        "mimeType": "text/xml",
        "relationship": "Data",
    }


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_option().build_payload().body) - _FILE_FIELDS

    assert sent == set(table_route("/forms/pdf/attach").fields) - _FILE_FIELDS


def test_with_every_option_set_it_runs_the_stage_embedding_the_file() -> None:
    assert _every_option()._stage() == AttachStage(
        _DATA,
        name="invoice.xml",
        mime_type="text/xml",
        relationship=AttachmentRelationship.DATA,
    )


def test_only_the_relationship_is_a_configuration_node() -> None:
    options = set(stage_option_fields(AttachStage))

    nodes = options & set(AttachPdfBuilder.configuration_nodes())

    assert nodes == {"relationship"}


def test_a_file_path_is_named_and_uploaded_by_its_last_segment(tmp_path: Path) -> None:
    path = tmp_path / "data.xml"
    _ = path.write_bytes(b"<data/>")

    builder = _builder().file(path)

    assert builder.build_payload().body == {
        "file": "data.xml",
        "files": (MultipartFile(path, "data.xml"),),
    }


def test_a_file_that_is_no_pdf_is_embedded_all_the_same() -> None:
    builder = _builder().files(_DOC).file(("notes.txt", b"notes"))

    builder._validate()

    assert builder.build_payload().body["files"] == (_DOC, MultipartFile(b"notes", "notes.txt"))


def test_the_file_keeps_its_name_when_the_pdfs_are_sorted_by_call() -> None:
    builder = _builder().files(_DOC).file(_DATA).sort_files_by_call()

    files = builder.build_payload().body["files"]

    assert isinstance(files, tuple)
    assert [file.filename for file in files] == ["000001-doc.pdf", "factur-x.xml"]


def test_a_file_with_no_name_left_once_sanitized_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="no name"):
        _ = _builder().file(("exports/", b"<x/>"))


def test_an_attachment_without_a_file_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).name("invoice.xml")

    with pytest.raises(MissingRequiredFieldError, match=r"file\(\)"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_file_to_the_attach_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).file(_DATA).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/attach",
        {"files": (_DOC, _DATA), "file": "factur-x.xml"},
    )

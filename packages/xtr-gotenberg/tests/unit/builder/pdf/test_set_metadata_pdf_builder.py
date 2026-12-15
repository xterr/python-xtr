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
from xtr_gotenberg.builder.pdf.set_metadata_pdf_builder import SetMetadataPdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import SetMetadataStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> SetMetadataPdfBuilder:
    return SetMetadataPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option() -> SetMetadataPdfBuilder:
    return (
        _builder()
        .title("Annual report")
        .author("Ada")
        .subject("Finances")
        .keywords("report, 2026")
        .creator("Writer")
        .producer("Gotenberg")
        .creation_date("D:20261001090000Z")
        .mod_date("D:20261002090000+01'00'")
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/set-metadata",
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


def test_every_entry_is_sent_as_given_under_the_field_gotenberg_reads() -> None:
    assert _every_option().build_payload().body == {
        "title": "Annual report",
        "author": "Ada",
        "subject": "Finances",
        "keywords": "report, 2026",
        "creator": "Writer",
        "producer": "Gotenberg",
        "creationDate": "D:20261001090000Z",
        "modDate": "D:20261002090000+01'00'",
    }


def test_with_every_entry_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_option().build_payload().body)

    assert sent == set(table_route("/forms/pdf/set-metadata").fields) - _FILE_FIELDS


def test_with_every_entry_set_it_runs_the_stage_writing_them() -> None:
    assert _every_option()._stage() == SetMetadataStage(
        title="Annual report",
        author="Ada",
        subject="Finances",
        keywords="report, 2026",
        creator="Writer",
        producer="Gotenberg",
        creation_date="D:20261001090000Z",
        mod_date="D:20261002090000+01'00'",
    )


def test_only_the_author_and_the_applications_are_configuration_nodes() -> None:
    options = set(stage_option_fields(SetMetadataStage))

    nodes = options & set(SetMetadataPdfBuilder.configuration_nodes())

    assert nodes == {"author", "creator", "producer"}


def test_a_date_that_is_no_pdf_date_is_refused() -> None:
    builder = _builder().files(_DOC).creation_date("2026-10-01")

    with pytest.raises(InvalidBuilderConfigurationError, match="creation_date must be a PDF date"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_nothing_for_a_date_gotenberg_refuses() -> None:
    client = RecordingClient()

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = await _builder(client).files(_DOC).mod_date("yesterday").generate()

    assert client.calls == []


@pytest.mark.anyio
async def test_generate_sends_the_entries_to_the_set_metadata_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).title("Report").generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/set-metadata",
        {"files": (_DOC,), "title": "Report"},
    )


@pytest.mark.anyio
async def test_the_pdf_comes_back_as_gotenberg_names_and_types_it() -> None:
    client = RecordingClient()
    client.response = streamed(
        headers={
            "Content-Type": "application/pdf",
            "Content-Disposition": 'attachment; filename="doc.pdf"',
        }
    )

    result = await _builder(client).files(_DOC).title("Report").generate()

    assert (result.get_content_type(), result.get_file_name()) == ("application/pdf", "doc.pdf")

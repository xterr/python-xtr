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
from xtr_gotenberg.builder.pdf.clear_metadata_pdf_builder import ClearMetadataPdfBuilder
from xtr_gotenberg.stage import ClearMetadataStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_A = MultipartFile(b"%PDF-a", "a.pdf")
_B = MultipartFile(b"%PDF-b", "b.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> ClearMetadataPdfBuilder:
    return ClearMetadataPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/clear-metadata",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={"files": lambda builder: builder.files(_A)},
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_dropping_signatures_is_asked_for_by_default() -> None:
    assert _builder().drop_signatures().build_payload().body == {"dropSignatures": "true"}


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_builder().drop_signatures(drop=False).build_payload().body)

    assert sent == set(table_route("/forms/pdf/clear-metadata").fields) - _FILE_FIELDS


def test_with_every_option_set_it_runs_the_stage_clearing_the_metadata() -> None:
    builder = _builder().drop_signatures(drop=False)

    assert builder._stage() == ClearMetadataStage(drop_signatures=False)


def test_dropping_signatures_is_a_configuration_node() -> None:
    options = set(stage_option_fields(ClearMetadataStage))

    nodes = options & set(ClearMetadataPdfBuilder.configuration_nodes())

    assert nodes == {"drop_signatures"}


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_alone_to_the_clear_metadata_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_A, _B).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == ("forms/pdf/clear-metadata", {"files": (_A, _B)})


@pytest.mark.anyio
async def test_several_pdfs_come_back_as_the_archive_gotenberg_names_and_types() -> None:
    client = RecordingClient()
    client.response = streamed(
        b"PK\x03\x04",
        {
            "Content-Type": "application/zip",
            "Content-Disposition": 'attachment; filename="cleared.zip"',
        },
    )

    result = await _builder(client).files(_A, _B).file_name("cleared").generate()

    assert (result.get_content_type(), result.get_file_name()) == (
        "application/zip",
        "cleared.zip",
    )

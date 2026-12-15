from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.flatten_transparency_pdf_builder import (
    FlattenTransparencyPdfBuilder,
)
from xtr_gotenberg.stage import FlattenTransparencyStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_ROUTE: Final = "/forms/pdf/flatten-transparency"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")

# What the route reads besides the flattening's options: the PDFs to flatten.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> FlattenTransparencyPdfBuilder:
    return FlattenTransparencyPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    _ROUTE,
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


def test_it_sends_each_option_of_its_stage_under_a_field_its_route_reads() -> None:
    sent = set(_builder().drop_signatures().build_payload().body)

    assert (
        sent
        == set(stage_option_fields(FlattenTransparencyStage).values())
        == set(table_route(_ROUTE).fields) - _FILE_FIELDS
    )


def test_dropping_signatures_is_asked_for_by_default() -> None:
    assert _builder().drop_signatures().build_payload().body == {"dropSignatures": "true"}


def test_its_options_describe_the_stage_it_runs() -> None:
    builder = _builder().drop_signatures(drop=False)

    assert builder._stage() == FlattenTransparencyStage(drop_signatures=False)


def test_dropping_signatures_is_a_configuration_node() -> None:
    assert "drop_signatures" in FlattenTransparencyPdfBuilder.configuration_nodes()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_to_the_flatten_transparency_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == ("forms/pdf/flatten-transparency", {"files": (_DOC,)})

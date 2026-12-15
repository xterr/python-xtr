from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.autotag_pdf_builder import AutotagPdfBuilder
from xtr_gotenberg.stage import AutotagStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_ROUTE: Final = "/forms/pdf/autotag"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")

# What the route reads: the PDFs to tag, and nothing else.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> AutotagPdfBuilder:
    return AutotagPdfBuilder(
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


def test_neither_its_stage_nor_its_route_has_an_option() -> None:
    assert not stage_option_fields(AutotagStage)
    assert set(table_route(_ROUTE).fields) == _FILE_FIELDS


def test_it_sends_only_the_pdfs_to_tag() -> None:
    assert _builder().files(_DOC).build_payload().body == {"files": (_DOC,)}


def test_it_runs_the_tagging_stage() -> None:
    assert _builder().files(_DOC)._stage() == AutotagStage()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_to_the_autotag_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == ("forms/pdf/autotag", {"files": (_DOC,)})

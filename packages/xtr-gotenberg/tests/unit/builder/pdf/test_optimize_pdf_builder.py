from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.optimize_pdf_builder import OptimizePdfBuilder
from xtr_gotenberg.stage import OptimizeStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> OptimizePdfBuilder:
    return OptimizePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_step_turned_off() -> OptimizePdfBuilder:
    return (
        _builder()
        .object_streams(pack=False)
        .dedup(dedup=False)
        .recompress_images(recompress=False)
        .compress_streams(compress=False)
        .subset_fonts(subset=False)
        .drop_signatures()
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/optimize",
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


def test_it_has_a_setter_named_after_each_option_of_its_stage() -> None:
    lacking = [
        option
        for option in stage_option_fields(OptimizeStage)
        if not callable(getattr(OptimizePdfBuilder, option, None))
    ]

    assert lacking == []


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_step_turned_off().build_payload().body)

    assert sent == set(table_route("/forms/pdf/optimize").fields) - _FILE_FIELDS


def test_each_step_turned_off_is_sent_as_false() -> None:
    assert _every_step_turned_off().build_payload().body == {
        "objectStreams": "false",
        "dedup": "false",
        "recompressImages": "false",
        "compressStreams": "false",
        "subsetFonts": "false",
        "dropSignatures": "true",
    }


def test_it_runs_the_stage_its_options_describe() -> None:
    assert _every_step_turned_off()._stage() == OptimizeStage(
        object_streams=False,
        dedup=False,
        recompress_images=False,
        compress_streams=False,
        subset_fonts=False,
        drop_signatures=True,
    )


def test_a_step_named_without_a_value_runs() -> None:
    assert _builder().subset_fonts().build_payload().body == {"subsetFonts": "true"}


def test_every_option_is_a_configuration_node() -> None:
    nodes = set(OptimizePdfBuilder.configuration_nodes())

    assert set(stage_option_fields(OptimizeStage)) <= nodes


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_to_the_optimize_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).recompress_images(recompress=False).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/optimize",
        {"files": (_DOC,), "recompressImages": "false"},
    )

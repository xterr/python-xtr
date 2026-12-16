from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.convert_colors_pdf_builder import ConvertColorsPdfBuilder
from xtr_gotenberg.enumeration import ColorTarget
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import ConvertColorsStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_ROUTE: Final = "/forms/pdf/convert-colors"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")

# What the route reads besides the conversion's options: the PDFs to convert.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> ConvertColorsPdfBuilder:
    return ConvertColorsPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option_set() -> ConvertColorsPdfBuilder:
    return _builder().target(ColorTarget.OUTPUT_INTENT).drop_signatures(drop=False)


CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "target": lambda builder: builder.target(ColorTarget.CMYK),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_sends_each_option_of_its_stage_under_a_field_its_route_reads() -> None:
    sent = set(_every_option_set().build_payload().body)

    assert (
        sent
        == set(stage_option_fields(ConvertColorsStage).values())
        == set(table_route(_ROUTE).fields) - _FILE_FIELDS
    )


def test_every_option_is_sent_as_gotenberg_reads_it() -> None:
    assert _every_option_set().build_payload().body == {
        "target": "output-intent",
        "dropSignatures": "false",
    }


def test_its_options_describe_the_stage_it_runs() -> None:
    assert _every_option_set()._stage() == ConvertColorsStage(
        ColorTarget.OUTPUT_INTENT, drop_signatures=False
    )


def test_the_target_and_dropping_signatures_are_configuration_nodes() -> None:
    assert {"target", "drop_signatures"} <= set(ConvertColorsPdfBuilder.configuration_nodes())


def test_a_conversion_without_a_target_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).drop_signatures()

    with pytest.raises(MissingRequiredFieldError, match=r"target\(\)"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_target_to_the_convert_colors_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).target(ColorTarget.GRAY).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/convert-colors",
        {"files": (_DOC,), "target": "gray"},
    )

from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.redact_pdf_builder import RedactPdfBuilder
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import RedactStage
from xtr_gotenberg.value_object import DownloadFrom, RedactionRegion
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_ROUTE: Final = "/forms/pdf/redact"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_NAME = RedactionRegion(1, 72.0, 700.0, 200.0, 14.0)
_IBAN = RedactionRegion(2, 72.0, 120.5, 240.0, 14.0)

# What the route reads besides the redaction's options: the PDFs to redact.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> RedactPdfBuilder:
    return RedactPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option_set() -> RedactPdfBuilder:
    return _builder().regions(_NAME, _IBAN).drop_signatures()


CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "regions": lambda builder: builder.regions(_NAME),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_sends_each_option_of_its_stage_under_a_field_its_route_reads() -> None:
    sent = set(_every_option_set().build_payload().body)

    assert (
        sent
        == set(stage_option_fields(RedactStage).values())
        == set(table_route(_ROUTE).fields) - _FILE_FIELDS
    )


def test_every_option_is_sent_as_gotenberg_reads_it() -> None:
    assert _every_option_set().build_payload().body == {
        "regions": (
            '[{"page":1,"x":72.0,"y":700.0,"width":200.0,"height":14.0},'
            '{"page":2,"x":72.0,"y":120.5,"width":240.0,"height":14.0}]'
        ),
        "dropSignatures": "true",
    }


def test_its_options_describe_the_stage_it_runs() -> None:
    assert _every_option_set()._stage() == RedactStage((_NAME, _IBAN), drop_signatures=True)


def test_dropping_signatures_is_a_configuration_node() -> None:
    assert "drop_signatures" in RedactPdfBuilder.configuration_nodes()


def test_the_regions_are_no_configuration_node() -> None:
    assert "regions" not in RedactPdfBuilder.configuration_nodes()


def test_a_redaction_of_no_region_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).regions(_NAME).regions()

    with pytest.raises(MissingRequiredFieldError, match=r"regions\(\)"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_regions_to_the_redact_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).regions(_NAME).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/redact",
        {
            "files": (_DOC,),
            "regions": '[{"page":1,"x":72.0,"y":700.0,"width":200.0,"height":14.0}]',
        },
    )

from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.timestamp_pdf_builder import TimestampPdfBuilder
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import TimestampStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})
_TSA: Final = "https://tsa.example.com/rfc3161"


def _builder(client: RecordingClient | None = None) -> TimestampPdfBuilder:
    return TimestampPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/timestamp",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "timestampUrl": lambda builder: builder.timestamp_url(_TSA),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_has_a_setter_named_after_each_option_of_its_stage() -> None:
    lacking = [
        option
        for option in stage_option_fields(TimestampStage)
        if not callable(getattr(TimestampPdfBuilder, option, None))
    ]

    assert lacking == []


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_builder().timestamp_url(_TSA).build_payload().body)

    assert sent == set(table_route("/forms/pdf/timestamp").fields) - _FILE_FIELDS


def test_the_authority_is_sent_as_given() -> None:
    assert _builder().timestamp_url(_TSA).build_payload().body == {"timestampUrl": _TSA}


def test_it_runs_the_stage_its_options_describe() -> None:
    assert _builder().timestamp_url(_TSA)._stage() == TimestampStage(_TSA)


def test_the_authority_is_configurable() -> None:
    assert "timestamp_url" in TimestampPdfBuilder.configuration_nodes()


def test_a_timestamp_without_an_authority_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC)

    with pytest.raises(MissingRequiredFieldError, match=r"timestamp_url\(\)"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_nothing_for_an_authority_that_is_no_http_url() -> None:
    client = RecordingClient()

    with pytest.raises(InvalidBuilderConfigurationError, match="timestamp_url"):
        _ = await _builder(client).files(_DOC).timestamp_url("ftp://tsa.example.com").generate()

    assert client.calls == []


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_to_the_timestamp_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).timestamp_url(_TSA).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/timestamp",
        {"files": (_DOC,), "timestampUrl": _TSA},
    )

from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.detach_pdf_builder import DetachPdfBuilder
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.stage import DetachStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> DetachPdfBuilder:
    return DetachPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/detach",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "name": lambda builder: builder.name("data.xml"),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_name_of_the_embedded_file_is_sent_as_given() -> None:
    assert _builder().name("data.xml").build_payload().body == {"name": "data.xml"}


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_builder().name("data.xml").build_payload().body)

    assert sent == set(table_route("/forms/pdf/detach").fields) - _FILE_FIELDS


def test_with_every_option_set_it_runs_the_stage_removing_the_file() -> None:
    assert _builder().name("data.xml")._stage() == DetachStage("data.xml")


def test_the_name_is_no_configuration_node() -> None:
    options = set(stage_option_fields(DetachStage))

    assert options & set(DetachPdfBuilder.configuration_nodes()) == set()


def test_a_removal_naming_no_file_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC)

    with pytest.raises(MissingRequiredFieldError, match=r"name\(\)"):
        builder._validate()


def test_an_empty_name_is_refused() -> None:
    builder = _builder().files(_DOC).name("")

    with pytest.raises(MissingRequiredFieldError, match="name of the embedded file"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_name_to_the_detach_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).name("data.xml").generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/detach",
        {"files": (_DOC,), "name": "data.xml"},
    )

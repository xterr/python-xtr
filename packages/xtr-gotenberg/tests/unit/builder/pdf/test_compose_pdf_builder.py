from __future__ import annotations

import json
from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from xtr_gotenberg.builder.pdf.compose_pdf_builder import ComposePdfBuilder
from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import DownloadFrom, Placement
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_LEFT = Placement(source_page=1, page=1, scale=0.5)
_RIGHT = Placement(source_page=2, page=1, x=420.0, scale=0.5)


def _builder(client: RecordingClient | None = None) -> ComposePdfBuilder:
    return ComposePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


CONTRACT: Final = BuilderContract(
    "/forms/pdf/compose",
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    # The route needs the size of its pages too, given by one option or two others, which
    # the field table cannot mark required: the request is only complete with one of them.
    required_field_setters={
        "files": lambda builder: builder.files(_DOC).paper_size(PaperSize.A4),
        "placements": lambda builder: builder.placements(_LEFT),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_the_placements_are_sent_as_one_json_array() -> None:
    builder = _builder().placements(_LEFT, _RIGHT)

    assert json.loads(str(builder.build_payload().body["placements"])) == [
        _LEFT.to_json(),
        _RIGHT.to_json(),
    ]


def test_the_page_size_is_sent_by_name_or_by_its_sides() -> None:
    builder = _builder().paper_size(PaperSize.A3).paper_width("297mm").paper_height("420mm")

    assert builder.build_payload().body == {
        "paperSize": "A3",
        "paperWidth": "297mm",
        "paperHeight": "420mm",
    }


def test_the_page_size_and_dropping_signatures_are_configuration_nodes() -> None:
    assert {"paper_size", "paper_width", "paper_height", "drop_signatures"} <= set(
        ComposePdfBuilder.configuration_nodes()
    )


def test_a_composition_without_a_page_size_is_refused() -> None:
    builder = _builder().files(_DOC).placements(_LEFT).paper_width("8.5in")

    with pytest.raises(MissingRequiredFieldError, match="size of its pages"):
        builder._validate()


def test_a_composition_placing_nothing_is_refused() -> None:
    builder = _builder().files(_DOC).paper_size(PaperSize.A4).placements()

    with pytest.raises(MissingRequiredFieldError, match=r"placements\(\)"):
        builder._validate()


def test_a_side_that_is_no_length_is_refused() -> None:
    builder = _builder().files(_DOC).placements(_LEFT).paper_width("wide").paper_height("1in")

    with pytest.raises(InvalidBuilderConfigurationError):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_layout_to_the_compose_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).paper_size(PaperSize.A4).placements(_LEFT).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, set(payload.body)) == (
        "forms/pdf/compose",
        {"files", "paperSize", "placements"},
    )

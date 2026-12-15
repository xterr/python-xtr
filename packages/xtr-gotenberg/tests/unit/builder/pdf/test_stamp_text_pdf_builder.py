from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.stamp_text_pdf_builder import StampTextPdfBuilder
from xtr_gotenberg.enumeration import StampPosition, StandardFont
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import StampTextStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_ROUTE: Final = "/forms/pdf/stamp-text"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")

# What the route reads besides the stamp's options: the PDFs to stamp.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> StampTextPdfBuilder:
    return StampTextPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option_set() -> StampTextPdfBuilder:
    return (
        _builder()
        .text("DRAFT")
        .pages("1-2")
        .x(10)
        .y(20.5)
        .position(StampPosition.TOP_RIGHT)
        .font_size(18)
        .font(StandardFont.COURIER_BOLD)
        .color("#ff0000")
        .opacity(0.25)
        .rotation(45)
    )


CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://example.com/a.pdf"),),
        "webhook_configuration": ("billing",),
    },
    required_field_setters={
        "files": lambda builder: builder.files(_DOC),
        "text": lambda builder: builder.text("DRAFT"),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_sends_each_option_of_its_stage_under_a_field_its_route_reads() -> None:
    sent = set(_every_option_set().build_payload().body)

    assert (
        sent
        == set(stage_option_fields(StampTextStage).values())
        == set(table_route(_ROUTE).fields) - _FILE_FIELDS
    )


def test_every_option_is_sent_as_gotenberg_reads_it() -> None:
    assert _every_option_set().build_payload().body == {
        "text": "DRAFT",
        "pages": "1-2",
        "x": "10",
        "y": "20.5",
        "position": "top-right",
        "fontSize": "18",
        "font": "Courier-Bold",
        "color": "#ff0000",
        "opacity": "0.25",
        "rotation": "45",
    }


def test_its_options_describe_the_stage_it_runs() -> None:
    assert _every_option_set()._stage() == StampTextStage(
        "DRAFT",
        pages="1-2",
        x=10,
        y=20.5,
        position=StampPosition.TOP_RIGHT,
        font_size=18,
        font=StandardFont.COURIER_BOLD,
        color="#ff0000",
        opacity=0.25,
        rotation=45,
    )


def test_how_and_where_the_text_is_stamped_are_configuration_nodes() -> None:
    assert {"x", "y", "position", "font_size", "font", "color", "opacity", "rotation"} <= set(
        StampTextPdfBuilder.configuration_nodes()
    )


def test_the_text_and_the_pages_are_no_configuration_nodes() -> None:
    assert {"text", "pages"}.isdisjoint(StampTextPdfBuilder.configuration_nodes())


def test_a_stamp_without_text_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).position(StampPosition.CENTER)

    with pytest.raises(MissingRequiredFieldError, match=r"text\(\)"):
        builder._validate()


def test_a_color_that_is_no_hexadecimal_rgb_is_refused() -> None:
    builder = _builder().files(_DOC).text("DRAFT").color("red")

    with pytest.raises(InvalidBuilderConfigurationError, match="#rrggbb"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_stamp_to_the_stamp_text_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).text("DRAFT").opacity(0.5).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/stamp-text",
        {"files": (_DOC,), "text": "DRAFT", "opacity": "0.5"},
    )

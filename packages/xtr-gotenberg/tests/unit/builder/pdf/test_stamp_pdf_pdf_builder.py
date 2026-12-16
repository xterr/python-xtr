from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.stamp_pdf_pdf_builder import StampPdfPdfBuilder
from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import StampPdfStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from pathlib import Path

_ROUTE: Final = "/forms/pdf/stamp-pdf"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_LETTERHEAD = MultipartFile(b"%PDF-letterhead", "letterhead.pdf")

# What the route reads besides the stamp's options: the PDFs to stamp.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> StampPdfPdfBuilder:
    return StampPdfPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option_set() -> StampPdfPdfBuilder:
    return (
        _builder()
        .source(_LETTERHEAD)
        .source_page(2)
        .pages("first")
        .x(0)
        .y(12.5)
        .position(StampPosition.TOP)
        .scale(0.5)
        .opacity(0.9)
        .rotation(90)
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
        "source": lambda builder: builder.source(_LETTERHEAD),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_sends_each_option_of_its_stage_under_a_field_its_route_reads() -> None:
    sent = set(_every_option_set().build_payload().body) - _FILE_FIELDS

    assert (
        sent
        == set(stage_option_fields(StampPdfStage).values())
        == set(table_route(_ROUTE).fields) - _FILE_FIELDS
    )


def test_every_option_is_sent_as_gotenberg_reads_it() -> None:
    assert _every_option_set().build_payload().body == {
        "source": "letterhead.pdf",
        "files": (_LETTERHEAD,),
        "sourcePage": "2",
        "pages": "first",
        "x": "0",
        "y": "12.5",
        "position": "top",
        "scale": "0.5",
        "opacity": "0.9",
        "rotation": "90",
    }


def test_its_options_describe_the_stage_it_runs() -> None:
    assert _every_option_set()._stage() == StampPdfStage(
        _LETTERHEAD,
        source_page=2,
        pages="first",
        x=0,
        y=12.5,
        position=StampPosition.TOP,
        scale=0.5,
        opacity=0.9,
        rotation=90,
    )


def test_a_source_path_is_named_and_uploaded_by_its_last_segment(tmp_path: Path) -> None:
    path = tmp_path / "letterhead.pdf"
    _ = path.write_bytes(b"%PDF-letterhead")

    builder = _builder().source(path)

    assert builder.build_payload().body == {
        "source": "letterhead.pdf",
        "files": (MultipartFile(path, "letterhead.pdf"),),
    }


def test_how_and_where_the_page_is_stamped_are_configuration_nodes() -> None:
    assert {"x", "y", "position", "scale", "opacity", "rotation"} <= set(
        StampPdfPdfBuilder.configuration_nodes()
    )


def test_the_source_its_page_and_the_pages_are_no_configuration_nodes() -> None:
    assert {"source", "source_page", "pages"}.isdisjoint(StampPdfPdfBuilder.configuration_nodes())


def test_a_stamp_without_a_source_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).source_page(1)

    with pytest.raises(MissingRequiredFieldError, match=r"source\(\)"):
        builder._validate()


def test_a_source_page_before_the_first_is_refused() -> None:
    builder = _builder().files(_DOC).source(_LETTERHEAD).source_page(0)

    with pytest.raises(InvalidBuilderConfigurationError, match="source_page"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_source_to_the_stamp_pdf_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).source(_LETTERHEAD).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/stamp-pdf",
        {"files": (_DOC, _LETTERHEAD), "source": "letterhead.pdf"},
    )

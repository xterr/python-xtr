from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.stamp_image_pdf_builder import StampImagePdfBuilder
from xtr_gotenberg.enumeration import StampPosition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.stage import StampImageStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

if TYPE_CHECKING:
    from pathlib import Path

_ROUTE: Final = "/forms/pdf/stamp-image"
_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_LOGO = MultipartFile(b"\x89PNG-logo", "logo.png")

# What the route reads besides the stamp's options: the PDFs to stamp.
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> StampImagePdfBuilder:
    return StampImagePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option_set() -> StampImagePdfBuilder:
    return (
        _builder()
        .image(_LOGO)
        .pages("1")
        .x(36)
        .y(-36)
        .position(StampPosition.BOTTOM_RIGHT)
        .width(72)
        .height(40.5)
        .opacity(0.8)
        .rotation(-15)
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
        "image": lambda builder: builder.image(_LOGO),
    },
)


@pytest.mark.anyio
async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_it_sends_each_option_of_its_stage_under_a_field_its_route_reads() -> None:
    sent = set(_every_option_set().build_payload().body) - _FILE_FIELDS

    assert (
        sent
        == set(stage_option_fields(StampImageStage).values())
        == set(table_route(_ROUTE).fields) - _FILE_FIELDS
    )


def test_every_option_is_sent_as_gotenberg_reads_it() -> None:
    assert _every_option_set().build_payload().body == {
        "image": "logo.png",
        "files": (_LOGO,),
        "pages": "1",
        "x": "36",
        "y": "-36",
        "position": "bottom-right",
        "width": "72",
        "height": "40.5",
        "opacity": "0.8",
        "rotation": "-15",
    }


def test_its_options_describe_the_stage_it_runs() -> None:
    assert _every_option_set()._stage() == StampImageStage(
        _LOGO,
        pages="1",
        x=36,
        y=-36,
        position=StampPosition.BOTTOM_RIGHT,
        width=72,
        height=40.5,
        opacity=0.8,
        rotation=-15,
    )


def test_an_image_path_is_named_and_uploaded_by_its_last_segment(tmp_path: Path) -> None:
    path = tmp_path / "logo.png"
    _ = path.write_bytes(b"\x89PNG")

    builder = _builder().image(path)

    assert builder.build_payload().body == {
        "image": "logo.png",
        "files": (MultipartFile(path, "logo.png"),),
    }


def test_how_and_where_the_image_is_stamped_are_configuration_nodes() -> None:
    assert {"x", "y", "position", "width", "height", "opacity", "rotation"} <= set(
        StampImagePdfBuilder.configuration_nodes()
    )


def test_the_image_and_the_pages_are_no_configuration_nodes() -> None:
    assert {"image", "pages"}.isdisjoint(StampImagePdfBuilder.configuration_nodes())


def test_a_stamp_without_an_image_is_refused_naming_the_setter() -> None:
    builder = _builder().files(_DOC).position(StampPosition.CENTER)

    with pytest.raises(MissingRequiredFieldError, match=r"image\(\)"):
        builder._validate()


def test_an_image_that_is_no_png_or_jpeg_is_refused() -> None:
    builder = _builder().files(_DOC).image(("logo.gif", b"GIF89a"))

    with pytest.raises(InvalidBuilderConfigurationError, match=r"'logo\.gif'"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_the_pdfs_and_the_image_to_the_stamp_image_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).image(_LOGO).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/stamp-image",
        {"files": (_DOC, _LOGO), "image": "logo.png"},
    )

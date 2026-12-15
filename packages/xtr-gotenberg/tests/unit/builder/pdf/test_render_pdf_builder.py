from __future__ import annotations

from typing import Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.behavior_builder import BILLING
from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder.pdf._stage_options import stage_option_fields
from xtr_gotenberg.builder.pdf.render_pdf_builder import RenderPdfBuilder
from xtr_gotenberg.enumeration import RenderFormat
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.processor import InMemoryProcessor
from xtr_gotenberg.stage import RenderStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfigurationRegistry

_DOC = MultipartFile(b"%PDF-doc", "doc.pdf")
_FILE_FIELDS: Final = frozenset({"files", "archives", "downloadFrom"})


def _builder(client: RecordingClient | None = None) -> RenderPdfBuilder:
    return RenderPdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": BILLING}),
    )


def _every_option() -> RenderPdfBuilder:
    return _builder().pages("1-2").dpi(300).format(RenderFormat.JPEG).quality(80)


CONTRACT: Final = BuilderContract(
    "/forms/pdf/render",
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


def test_every_option_is_sent_under_the_field_gotenberg_reads() -> None:
    assert _every_option().build_payload().body == {
        "pages": "1-2",
        "dpi": "300",
        "format": "jpeg",
        "quality": "80",
    }


def test_with_every_option_set_it_sends_each_field_its_route_reads() -> None:
    sent = set(_every_option().build_payload().body)

    assert sent == set(table_route("/forms/pdf/render").fields) - _FILE_FIELDS


def test_with_every_option_set_it_runs_the_stage_drawing_the_pages() -> None:
    assert _every_option()._stage() == RenderStage(
        pages="1-2", dpi=300, format=RenderFormat.JPEG, quality=80
    )


def test_the_resolution_format_and_quality_are_configuration_nodes() -> None:
    options = set(stage_option_fields(RenderStage))

    nodes = options & set(RenderPdfBuilder.configuration_nodes())

    assert nodes == {"dpi", "format", "quality"}


def test_a_jpeg_quality_is_taken() -> None:
    builder = _builder().files(_DOC).format(RenderFormat.JPEG).quality(80)

    builder._validate()


def test_a_quality_for_png_is_refused() -> None:
    builder = _builder().files(_DOC).format(RenderFormat.PNG).quality(80)

    with pytest.raises(InvalidBuilderConfigurationError, match="only applies to the jpeg format"):
        builder._validate()


def test_a_quality_without_a_format_is_refused_as_png_is_drawn() -> None:
    builder = _builder().files(_DOC).quality(80)

    with pytest.raises(InvalidBuilderConfigurationError, match="only applies to the jpeg format"):
        builder._validate()


def test_a_quality_above_100_is_refused() -> None:
    builder = _builder().files(_DOC).format(RenderFormat.JPEG).quality(101)

    with pytest.raises(InvalidBuilderConfigurationError, match="from 1 to 100"):
        builder._validate()


def test_a_resolution_below_1_is_refused() -> None:
    builder = _builder().files(_DOC).dpi(0)

    with pytest.raises(InvalidBuilderConfigurationError, match="dpi must be 1 or more"):
        builder._validate()


@pytest.mark.anyio
async def test_generate_sends_nothing_for_a_quality_gotenberg_refuses() -> None:
    client = RecordingClient()

    with pytest.raises(InvalidBuilderConfigurationError):
        _ = await _builder(client).files(_DOC).format(RenderFormat.PNG).quality(80).generate()

    assert client.calls == []


@pytest.mark.anyio
async def test_generate_sends_the_jpeg_options_to_the_render_route() -> None:
    client = RecordingClient()

    _ = await _builder(client).files(_DOC).format(RenderFormat.JPEG).quality(80).generate()

    [(endpoint, payload)] = client.calls
    assert (endpoint, payload.body) == (
        "forms/pdf/render",
        {"files": (_DOC,), "format": "jpeg", "quality": "80"},
    )


@pytest.mark.anyio
@pytest.mark.parametrize(
    ("content_type", "file_name"),
    [
        ("image/png", "doc_1.png"),
        ("image/jpeg", "doc_1.jpeg"),
        ("application/zip", "pages.zip"),
    ],
)
async def test_the_images_come_back_as_gotenberg_names_and_types_them(
    content_type: str, file_name: str
) -> None:
    client = RecordingClient()
    client.response = streamed(
        headers={
            "Content-Type": content_type,
            "Content-Disposition": f'attachment; filename="{file_name}"',
        }
    )

    result = await _builder(client).files(_DOC).generate()

    assert (result.get_content_type(), result.get_file_name()) == (content_type, file_name)


@pytest.mark.anyio
async def test_the_image_is_handed_to_the_processor_as_it_arrives() -> None:
    client = RecordingClient()
    client.response = streamed([b"\x89PNG", b"\r\n\x1a\n"], {"Content-Type": "image/png"})
    builder = _builder(client).files(_DOC).processor(InMemoryProcessor())

    result = await builder.generate()

    assert await result.process() == b"\x89PNG\r\n\x1a\n"

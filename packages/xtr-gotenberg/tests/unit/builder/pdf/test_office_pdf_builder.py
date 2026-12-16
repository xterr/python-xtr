from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_http_client_contracts import MultipartFile

from tests.support.builder_contract import BuilderContract
from tests.support.recording_client import RecordingClient
from tests.support.route_table import table_route
from tests.support.streamed_response import streamed
from xtr_gotenberg.builder import Payload
from xtr_gotenberg.builder.pdf.office_pdf_builder import OfficePdfBuilder
from xtr_gotenberg.enumeration import (
    ImageResolutionDpi,
    InitialView,
    LibreOfficeExtension,
    Magnification,
    NativePdfa,
    PageLayout,
    PaperSize,
)
from xtr_gotenberg.exception import (
    GotenbergError,
    InvalidBuilderConfigurationError,
    MissingRequiredFieldError,
)
from xtr_gotenberg.stage import MergeStage, RotateStage, StampImageStage
from xtr_gotenberg.value_object import DownloadFrom
from xtr_gotenberg.version import CheckedVersionFetcher, StaticVersionFetcher, version_policy
from xtr_gotenberg.webhook import WebhookConfiguration, WebhookConfigurationRegistry

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping
    from pathlib import Path

pytestmark = pytest.mark.anyio

_ROUTE: Final = "/forms/libreoffice/convert"
_DOCX: Final = MultipartFile(b"PK-docx", "report.docx")
_BILLING: Final = WebhookConfiguration(
    "https://billing.example.com/file", "https://billing.example.com/events"
)


def _builder(client: RecordingClient | None = None) -> OfficePdfBuilder:
    return OfficePdfBuilder(
        RecordingClient() if client is None else client,
        CheckedVersionFetcher(StaticVersionFetcher(version_policy.PINNED)),
        WebhookConfigurationRegistry({"billing": _BILLING}),
    )


CONTRACT: Final = BuilderContract(
    _ROUTE,
    _builder,
    node_arguments={
        "download_from": (DownloadFrom("https://files.example.com/report.docx"),),
        "webhook_configuration": ("billing",),
        "locale": ("en-AU",),
        "paper_width": ("210mm",),
        "paper_height": ("297mm",),
        "native_watermark_color": ("#ff0000",),
    },
    required_field_setters={"files": lambda builder: builder.files(_DOCX)},
)

_REFUSED_TOGETHER: Final[
    Mapping[str, tuple[Callable[[OfficePdfBuilder], OfficePdfBuilder], type[GotenbergError]]]
] = {
    "one paper side": (
        lambda builder: builder.paper_width("210mm"),
        MissingRequiredFieldError,
    ),
    "both watermarks": (
        lambda builder: builder.native_watermark_text("A").native_tiled_watermark_text("B"),
        InvalidBuilderConfigurationError,
    ),
    "PDF/A-4 with PDF/UA": (
        lambda builder: builder.native_pdfa(NativePdfa.PDF_A_4).native_pdfua(),
        InvalidBuilderConfigurationError,
    ),
}
"""Each request Gotenberg refuses for options it does not take together, and the error."""


def _every_option(builder: OfficePdfBuilder) -> OfficePdfBuilder:
    """Set every option the route reads, each to a value other than Gotenberg's own."""
    return (
        builder.files(_DOCX)
        .archives(("more.zip", b"PK"))
        .download_from(DownloadFrom("https://files.example.com/slides.pptx"))
        .stages(MergeStage())
        .password("s3cret")
        .locale("de-DE")
        .landscape()
        .paper_size(PaperSize.A5)
        .paper_width("148mm")
        .paper_height("21cm")
        .native_pages("1-3")
        .single_page()
        .skip_empty_pages()
        .update_indexes(update=False)
        .show_tracked_changes()
        .fail_on_missing_fonts()
        .export_form_fields(export=False)
        .allow_duplicate_field_names()
        .native_bookmarks(export=False)
        .export_bookmarks_to_pdf_destination()
        .export_placeholders()
        .export_notes()
        .export_notes_in_margin()
        .export_notes_pages()
        .export_only_notes_pages()
        .export_hidden_slides()
        .use_transition_effects(use=False)
        .convert_ooo_target_to_pdf_target()
        .export_links_relative_fsys()
        .add_original_document_as_stream()
        .native_quality(75)
        .native_lossless_image_compression()
        .native_reduce_image_resolution()
        .native_max_image_resolution(ImageResolutionDpi.DPI_150)
        .downscale_images_to(3072)
        .native_watermark_text("CONFIDENTIAL")
        .native_watermark_color("#ff0000")
        .native_watermark_font_size(40)
        .native_watermark_rotation(45)
        .native_watermark_font("Liberation Sans")
        .native_tiled_watermark_text("DRAFT")
        .native_pdfa(NativePdfa.PDF_A_3B)
        .native_pdfua()
        .native_tagged_pdf()
        .initial_view(InitialView.OUTLINE)
        .initial_page(2)
        .magnification(Magnification.ZOOM)
        .zoom(150)
        .page_layout(PageLayout.ONE_COLUMN)
        .open_bookmark_levels(2)
        .resize_window_to_initial_page()
        .center_window()
        .open_in_full_screen_mode()
        .display_pdf_document_title(display=False)
        .hide_viewer_menubar()
        .hide_viewer_toolbar()
        .hide_viewer_window_controls()
    )


async def test_it_meets_its_route() -> None:
    await CONTRACT.assert_all()


def test_a_setter_writes_every_field_the_route_reads() -> None:
    payload = _every_option(_builder()).build_payload()

    assert set(payload.body) == set(table_route(_ROUTE).fields)


def test_every_field_is_written_the_way_the_route_reads_it() -> None:
    CONTRACT.assert_payload(_every_option(_builder()).build_payload())


@pytest.mark.parametrize(
    "name", ["report.docx", "REPORT.DOCX", "budget.xlsx", "slides.odp", "notes.txt", "page.html"]
)
def test_a_document_libreoffice_converts_is_taken_in_any_case(name: str) -> None:
    body = _builder().files((name, b"document")).build_payload().body

    assert body == {"files": (MultipartFile(b"document", name),)}


def test_every_extension_libreoffice_converts_is_taken() -> None:
    documents = [(f"document{extension}", b"document") for extension in LibreOfficeExtension]

    files = _builder().files(*documents).build_payload().body["files"]

    assert len(files) == len(LibreOfficeExtension)


@pytest.mark.parametrize("name", ["setup.exe", "book.epub", "archive.zip", "README"])
def test_a_file_libreoffice_does_not_convert_is_refused_naming_it(name: str) -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=name):
        _ = _builder().files((name, b"bytes"))


def test_one_refused_file_is_named_alone_with_its_extension() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match=r"'setup\.exe': its extension is"):
        _ = _builder().files(("setup.exe", b"bytes"))


def test_several_refused_files_are_named_together_with_their_extensions() -> None:
    with pytest.raises(
        InvalidBuilderConfigurationError, match=r"'setup\.exe', 'book\.epub': their extensions are"
    ):
        _ = _builder().files(("setup.exe", b"bytes"), ("book.epub", b"bytes"))


def test_a_refused_file_is_not_buried_under_every_extension_libreoffice_reads() -> None:
    with pytest.raises(InvalidBuilderConfigurationError) as refusal:
        _ = _builder().files(("setup.exe", b"bytes"))

    assert ".docx" not in str(refusal.value)


def test_a_document_given_by_its_path_is_uploaded_from_that_path(tmp_path: Path) -> None:
    path = tmp_path / "lease.odt"
    _ = path.write_bytes(b"PK-lease")

    body = _builder().files(path).build_payload().body

    assert body == {"files": (MultipartFile(path, "lease.odt"),)}


async def test_generate_sends_the_documents_and_their_options_to_the_libreoffice_route() -> None:
    client = RecordingClient()
    builder = _builder(client).files(_DOCX).landscape().native_pdfa(NativePdfa.PDF_A_2B)

    _ = await builder.stages(RotateStage(90)).generate()

    assert client.calls == [
        (
            "forms/libreoffice/convert",
            Payload(
                {
                    "files": (_DOCX,),
                    "landscape": "true",
                    "nativePdfa": "PDF/A-2b",
                    "stages": '[{"op":"rotate","angle":90}]',
                },
                {},
            ),
        )
    ]


async def test_a_file_a_stage_reads_is_sent_whatever_its_extension() -> None:
    stamp = MultipartFile(b"\x89PNG", "logo.png")
    client = RecordingClient()

    _ = await _builder(client).files(_DOCX).stages(StampImageStage(stamp)).generate()

    [(_, payload)] = client.calls
    assert payload.body["files"] == (_DOCX, stamp)


async def test_a_request_without_a_document_is_refused_before_anything_is_sent() -> None:
    client = RecordingClient()

    with pytest.raises(MissingRequiredFieldError, match="file"):
        _ = await _builder(client).landscape().generate()

    assert client.calls == []


def test_a_downloaded_document_is_a_document_to_convert() -> None:
    builder = _builder().download_from(DownloadFrom("https://files.example.com/report.docx"))

    builder._validate()


@pytest.mark.parametrize(("give", "error"), _REFUSED_TOGETHER.values(), ids=list(_REFUSED_TOGETHER))
async def test_options_gotenberg_refuses_together_are_refused_before_anything_is_sent(
    give: Callable[[OfficePdfBuilder], OfficePdfBuilder], error: type[GotenbergError]
) -> None:
    client = RecordingClient()
    builder = give(_builder(client).files(_DOCX))

    with pytest.raises(error):
        _ = await builder.generate()

    assert client.calls == []


async def test_generate_async_hands_the_document_to_the_named_webhook() -> None:
    client = RecordingClient()
    client.response = streamed(b"", status=204)

    _ = await _builder(client).files(_DOCX).webhook_configuration("billing").generate_async()

    [(_, payload)] = client.calls
    assert payload.headers == {
        "Gotenberg-Webhook-Url": "https://billing.example.com/file",
        "Gotenberg-Webhook-Events-Url": "https://billing.example.com/events",
    }

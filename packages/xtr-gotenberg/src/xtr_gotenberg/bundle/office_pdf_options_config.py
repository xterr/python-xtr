"""The defaults of every builder converting office documents to PDF through LibreOffice."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Final, final

from xtr_gotenberg.builder.pdf import OfficePdfBuilder
from xtr_gotenberg.enumeration import (
    FileOrder,
    ImageResolutionDpi,
    InitialView,
    Magnification,
    NativePdfa,
    NativePdfua,
    PageLayout,
    PaperSize,
)
from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.value_object import DownloadFrom

from ._builder_options_config import BuilderOptionsConfig
from ._option_checks import (
    COLOR,
    LANGUAGE_TAG,
    check_at_least,
    check_between,
    check_finite,
    check_text,
    is_set,
    length_of,
    refused,
)

__all__ = ["OfficePdfOptionsConfig"]

_ALL_BOOKMARK_LEVELS: Final = -1
_BOOKMARK_LEVELS: Final = (1, 10)
_QUALITIES: Final = (1, 100)
_SIDES: Final = ("paper_width", "paper_height")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OfficePdfOptionsConfig(BuilderOptionsConfig):
    """The defaults of every builder converting office documents to PDF through LibreOffice.

    Set on each builder ``pdf().office()`` makes, before the code making it sets anything. The
    password a protected document opens with is kept out of the ``repr``.
    """

    builder_class = OfficePdfBuilder

    initial_view: InitialView | None = None
    initial_page: int | None = None
    magnification: Magnification | None = None
    zoom: int | None = None
    page_layout: PageLayout | None = None
    open_bookmark_levels: int | None = None
    resize_window_to_initial_page: bool | None = None
    center_window: bool | None = None
    open_in_full_screen_mode: bool | None = None
    display_pdf_document_title: bool | None = None
    hide_viewer_menubar: bool | None = None
    hide_viewer_toolbar: bool | None = None
    hide_viewer_window_controls: bool | None = None
    native_pdfa: NativePdfa | None = None
    native_pdfua: NativePdfua | None = None
    native_tagged_pdf: bool | None = None
    native_watermark_text: str | None = None
    native_watermark_color: str | None = None
    native_watermark_font_size: int | None = None
    native_watermark_rotation: float | None = None
    native_watermark_font: str | None = None
    native_tiled_watermark_text: str | None = None
    native_quality: int | None = None
    native_lossless_image_compression: bool | None = None
    native_reduce_image_resolution: bool | None = None
    native_max_image_resolution: ImageResolutionDpi | None = None
    downscale_images_to: int | None = None
    export_form_fields: bool | None = None
    allow_duplicate_field_names: bool | None = None
    native_bookmarks: bool | None = None
    export_bookmarks_to_pdf_destination: bool | None = None
    export_placeholders: bool | None = None
    export_notes: bool | None = None
    export_notes_in_margin: bool | None = None
    export_notes_pages: bool | None = None
    export_only_notes_pages: bool | None = None
    export_hidden_slides: bool | None = None
    use_transition_effects: bool | None = None
    convert_ooo_target_to_pdf_target: bool | None = None
    export_links_relative_fsys: bool | None = None
    add_original_document_as_stream: bool | None = None
    password: str | None = field(default=None, repr=False)
    locale: str | None = None
    landscape: bool | None = None
    paper_size: PaperSize | None = None
    paper_width: str | float | None = None
    paper_height: str | float | None = None
    native_pages: str | None = None
    single_page: bool | None = None
    skip_empty_pages: bool | None = None
    update_indexes: bool | None = None
    show_tracked_changes: bool | None = None
    fail_on_missing_fonts: bool | None = None
    webhook_configuration: str | None = None
    download_from: tuple[DownloadFrom, ...] | None = None
    file_order: FileOrder | None = None

    def __post_init__(self) -> None:
        """Refuse what the builder refuses, as each option is set or as the request is checked.

        Raises:
            InvalidBuilderConfigurationError: When a number is outside what LibreOffice takes,
                the watermark's color is not ``#rrggbb``, the locale is no language tag, a side
                of the paper is no length or is given without the other and without a paper
                size, both watermarks are asked for, or PDF/A-4 is asked for with PDF/UA.
        """
        self._check_viewer_preferences()
        check_text(self, "native_watermark_color", COLOR)
        check_at_least(self, "native_watermark_font_size", 0)
        check_finite(self, "native_watermark_rotation")
        check_between(self, "native_quality", _QUALITIES)
        check_at_least(self, "downscale_images_to", 0)
        check_text(self, "locale", LANGUAGE_TAG)
        self._check_paper_sides()
        text, tiled_text = self.native_watermark_text, self.native_tiled_watermark_text
        # An empty text draws no watermark, leaving the other one free.
        if is_set(text) and is_set(tiled_text) and text and tiled_text:
            raise InvalidBuilderConfigurationError(
                f"{type(self).__name__} asks for both watermarks; LibreOffice draws one "
                "watermark: a text across the page or a tiled one, not both"
            )
        if self.native_pdfa is NativePdfa.PDF_A_4 and self.native_pdfua is not None:
            raise InvalidBuilderConfigurationError(
                f"{type(self).__name__} asks for PDF/A-4 with PDF/UA, which LibreOffice claims "
                "without meeting: add a remediate stage with both profiles instead"
            )

    def _check_viewer_preferences(self) -> None:
        """Refuse a page, a zoom or bookmark levels a reader cannot open the document at."""
        check_at_least(self, "initial_page", 1)
        check_at_least(self, "zoom", 1)
        levels = self.open_bookmark_levels
        lowest, highest = _BOOKMARK_LEVELS
        if is_set(levels) and levels != _ALL_BOOKMARK_LEVELS and not lowest <= levels <= highest:
            raise refused(self, "open_bookmark_levels", "must be -1, or from 1 to 10")

    def _check_paper_sides(self) -> None:
        """Refuse a side of the paper that is no length, or one without the other or a size."""
        for side in _SIDES:
            _ = length_of(self, side)
        width, height = self.paper_width, self.paper_height
        if self.paper_size is not None or (width is None) == (height is None):
            return
        given, missing = ("width", "height") if height is None else ("height", "width")
        raise InvalidBuilderConfigurationError(
            f"{type(self).__name__} gives a paper_{given} with no paper_{missing}, and no "
            f"paper_size to take it from: Gotenberg takes both sides together"
        )

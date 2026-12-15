"""The defaults of every builder printing a page to PDF through Chromium."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._chromium_options_config import ChromiumOptionsConfig
from ._option_checks import check_between, length_of, refused

__all__ = ["ChromiumPdfOptionsConfig"]

_LENGTHS: Final = (
    "paper_width",
    "paper_height",
    "margin_top",
    "margin_bottom",
    "margin_left",
    "margin_right",
)

# Chromium's own range for the print scale.
_SCALES: Final = (0.1, 2.0)


@dataclass(frozen=True, slots=True, kw_only=True)
class ChromiumPdfOptionsConfig(ChromiumOptionsConfig):
    """The defaults of every builder printing a page to PDF through Chromium.

    Those of every Chromium page, and the paper the page is printed on, what of it is
    printed, and the templates of the header and the footer printed on each page.
    """

    paper_size: PaperSize | None = None
    paper_width: str | float | None = None
    paper_height: str | float | None = None
    margin_top: str | float | None = None
    margin_bottom: str | float | None = None
    margin_left: str | float | None = None
    margin_right: str | float | None = None
    landscape: bool | None = None
    prefer_css_page_size: bool | None = None
    scale: float | None = None
    print_background: bool | None = None
    omit_background: bool | None = None
    single_page: bool | None = None
    native_pages: str | None = None
    native_bookmarks: bool | None = None
    native_tagged_pdf: bool | None = None
    header: str | None = None
    footer: str | None = None

    def __post_init__(self) -> None:
        """Refuse what the builder refuses: a length or a scale Chromium cannot print with.

        Raises:
            InvalidBuilderConfigurationError: When a length is no length, or a negative one;
                the scale is outside 0.1 to 2; the background is dropped where it is not
                printed, which Gotenberg refuses; or a Chromium page option is refused.
        """
        super().__post_init__()
        for option in _LENGTHS:
            length = length_of(self, option)
            if length is not None and length < 0:
                raise refused(self, option, "must be a length of 0 or more")
        check_between(self, "scale", _SCALES)
        if self.omit_background is True and self.print_background in {None, False}:
            raise InvalidBuilderConfigurationError(
                f"{type(self).__name__}.omit_background needs print_background=True too: "
                "Gotenberg drops the page's white background only over a printed background"
            )

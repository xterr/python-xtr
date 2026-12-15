"""The defaults of every builder printing an HTML page to PDF through Chromium."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import HtmlPdfBuilder

from ._chromium_pdf_options_config import ChromiumPdfOptionsConfig

__all__ = ["HtmlPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class HtmlPdfOptionsConfig(ChromiumPdfOptionsConfig):
    """The defaults of every builder printing an HTML page to PDF through Chromium.

    Set on each builder ``pdf().html()`` makes, before the code making it sets anything.
    """

    builder_class = HtmlPdfBuilder

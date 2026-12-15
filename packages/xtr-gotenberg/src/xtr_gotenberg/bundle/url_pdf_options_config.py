"""The defaults of every builder printing the page at a URL to PDF through Chromium."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import UrlPdfBuilder

from ._chromium_pdf_options_config import ChromiumPdfOptionsConfig

__all__ = ["UrlPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class UrlPdfOptionsConfig(ChromiumPdfOptionsConfig):
    """The defaults of every builder printing the page at a URL to PDF through Chromium.

    Set on each builder ``pdf().url()`` makes, before the code making it sets anything.
    """

    builder_class = UrlPdfBuilder

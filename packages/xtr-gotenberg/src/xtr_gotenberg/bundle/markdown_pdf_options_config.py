"""The defaults of every builder printing Markdown files to PDF through Chromium."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import MarkdownPdfBuilder

from ._chromium_pdf_options_config import ChromiumPdfOptionsConfig

__all__ = ["MarkdownPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class MarkdownPdfOptionsConfig(ChromiumPdfOptionsConfig):
    """The defaults of every builder printing Markdown files to PDF through Chromium.

    Set on each builder ``pdf().markdown()`` makes, before the code making it sets anything.
    """

    builder_class = MarkdownPdfBuilder

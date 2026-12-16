"""The defaults of every builder reading the bookmarks of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ReadBookmarksPdfBuilder

from ._pdf_read_options_config import PdfReadOptionsConfig

__all__ = ["ReadBookmarksPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ReadBookmarksPdfOptionsConfig(PdfReadOptionsConfig):
    """The defaults of every builder reading the bookmarks of each PDF.

    Set on each builder ``pdf().read_bookmarks()`` makes, before the code making it sets anything.
    """

    builder_class = ReadBookmarksPdfBuilder

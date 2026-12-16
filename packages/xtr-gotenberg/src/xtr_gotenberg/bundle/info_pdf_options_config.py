"""The defaults of every builder reading the info of each PDF: its pages, its version."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import InfoPdfBuilder

from ._pdf_read_options_config import PdfReadOptionsConfig

__all__ = ["InfoPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class InfoPdfOptionsConfig(PdfReadOptionsConfig):
    """The defaults of every builder reading the info of each PDF: its pages, its version.

    Set on each builder ``pdf().info()`` makes, before the code making it sets anything.
    """

    builder_class = InfoPdfBuilder

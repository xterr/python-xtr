"""The defaults of every builder reading the form fields of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ReadFormPdfBuilder

from ._pdf_read_options_config import PdfReadOptionsConfig

__all__ = ["ReadFormPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ReadFormPdfOptionsConfig(PdfReadOptionsConfig):
    """The defaults of every builder reading the form fields of each PDF.

    Set on each builder ``pdf().read_form()`` makes, before the code making it sets anything.
    """

    builder_class = ReadFormPdfBuilder

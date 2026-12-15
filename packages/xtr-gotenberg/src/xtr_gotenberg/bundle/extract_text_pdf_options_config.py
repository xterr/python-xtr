"""The defaults of every builder writing out the text of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ExtractTextPdfBuilder
from xtr_gotenberg.enumeration import ExtractTextFormat

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["ExtractTextPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ExtractTextPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder writing out the text of each PDF.

    Set on each builder ``pdf().extract_text()`` makes, before the code making it sets anything.
    """

    builder_class = ExtractTextPdfBuilder

    format: ExtractTextFormat | None = None
    invisible: bool | None = None
    artifacts: bool | None = None
    annotations: bool | None = None

"""The defaults of every builder inserting the pages of another PDF into each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import InsertPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["InsertPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class InsertPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder inserting the pages of another PDF into each PDF.

    Set on each builder ``pdf().insert()`` makes, before the code making it sets anything.
    """

    builder_class = InsertPdfBuilder

    drop_signatures: bool | None = None

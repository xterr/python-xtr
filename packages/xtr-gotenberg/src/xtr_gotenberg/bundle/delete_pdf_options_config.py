"""The defaults of every builder removing pages from each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import DeletePdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["DeletePdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DeletePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder removing pages from each PDF.

    Set on each builder ``pdf().delete()`` makes, before the code making it sets anything.
    """

    builder_class = DeletePdfBuilder

    drop_signatures: bool | None = None

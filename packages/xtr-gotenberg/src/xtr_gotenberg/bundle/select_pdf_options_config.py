"""The defaults of every builder keeping some pages of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import SelectPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["SelectPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SelectPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder keeping some pages of each PDF.

    Set on each builder ``pdf().select()`` makes, before the code making it sets anything.
    """

    builder_class = SelectPdfBuilder

    drop_signatures: bool | None = None

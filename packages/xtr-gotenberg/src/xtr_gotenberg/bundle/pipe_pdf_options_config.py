"""The defaults of every builder running PDF operations on PDFs, one after the other."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import PipePdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["PipePdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class PipePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder running PDF operations on PDFs, one after the other.

    Set on each builder ``pdf().pipe()`` makes, before the code making it sets anything.
    """

    builder_class = PipePdfBuilder

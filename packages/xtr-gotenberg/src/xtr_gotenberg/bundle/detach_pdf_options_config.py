"""The defaults of every builder removing an embedded file from each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import DetachPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["DetachPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DetachPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder removing an embedded file from each PDF.

    Set on each builder ``pdf().detach()`` makes, before the code making it sets anything.
    """

    builder_class = DetachPdfBuilder

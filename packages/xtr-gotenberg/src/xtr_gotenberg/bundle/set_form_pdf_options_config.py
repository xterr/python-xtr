"""The defaults of every builder filling the form fields of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import SetFormPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["SetFormPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetFormPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder filling the form fields of each PDF.

    Set on each builder ``pdf().set_form()`` makes, before the code making it sets anything.
    """

    builder_class = SetFormPdfBuilder

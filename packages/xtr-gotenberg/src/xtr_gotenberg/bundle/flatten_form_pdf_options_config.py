"""The defaults of every builder burning the form fields of each PDF into its pages."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import FlattenFormPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["FlattenFormPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class FlattenFormPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder burning the form fields of each PDF into its pages.

    Set on each builder ``pdf().flatten_form()`` makes, before the code making it sets anything.
    """

    builder_class = FlattenFormPdfBuilder

    drop_signatures: bool | None = None

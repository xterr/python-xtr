"""The defaults of every builder tagging untagged PDFs."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import AutotagPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["AutotagPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class AutotagPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder tagging untagged PDFs.

    Set on each builder ``pdf().autotag()`` makes, before the code making it sets anything.
    """

    builder_class = AutotagPdfBuilder

"""The defaults of every builder redacting regions of the pages of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import RedactPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["RedactPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RedactPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder redacting regions of the pages of each PDF.

    Set on each builder ``pdf().redact()`` makes, before the code making it sets anything.
    """

    builder_class = RedactPdfBuilder

    drop_signatures: bool | None = None

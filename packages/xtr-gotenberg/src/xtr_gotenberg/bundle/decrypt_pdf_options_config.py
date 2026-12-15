"""The defaults of every builder removing the encryption of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import DecryptPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["DecryptPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class DecryptPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder removing the encryption of each PDF.

    Set on each builder ``pdf().decrypt()`` makes, before the code making it sets anything.
    """

    builder_class = DecryptPdfBuilder

    drop_signatures: bool | None = None

"""The defaults of every builder making the transparent content of each PDF opaque."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import FlattenTransparencyPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["FlattenTransparencyPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class FlattenTransparencyPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder making the transparent content of each PDF opaque.

    Set on each builder ``pdf().flatten_transparency()`` makes, before the code making it sets
    anything.
    """

    builder_class = FlattenTransparencyPdfBuilder

    drop_signatures: bool | None = None

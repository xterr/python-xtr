"""The defaults of every builder shrinking each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import OptimizePdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["OptimizePdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OptimizePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder shrinking each PDF.

    Set on each builder ``pdf().optimize()`` makes, before the code making it sets anything.
    """

    builder_class = OptimizePdfBuilder

    object_streams: bool | None = None
    dedup: bool | None = None
    recompress_images: bool | None = None
    compress_streams: bool | None = None
    subset_fonts: bool | None = None
    drop_signatures: bool | None = None

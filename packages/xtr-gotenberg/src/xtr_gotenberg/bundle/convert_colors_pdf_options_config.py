"""The defaults of every builder converting the colors of each PDF to one color space."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ConvertColorsPdfBuilder
from xtr_gotenberg.enumeration import ColorTarget

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["ConvertColorsPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ConvertColorsPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder converting the colors of each PDF to one color space.

    Set on each builder ``pdf().convert_colors()`` makes, before the code making it sets anything.
    """

    builder_class = ConvertColorsPdfBuilder

    target: ColorTarget | None = None
    drop_signatures: bool | None = None

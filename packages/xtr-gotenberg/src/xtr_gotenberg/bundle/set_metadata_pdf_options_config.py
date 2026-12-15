"""The defaults of every builder writing the document information of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import SetMetadataPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["SetMetadataPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetMetadataPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder writing the document information of each PDF.

    Set on each builder ``pdf().set_metadata()`` makes, before the code making it sets anything.
    """

    builder_class = SetMetadataPdfBuilder

    author: str | None = None
    creator: str | None = None
    producer: str | None = None

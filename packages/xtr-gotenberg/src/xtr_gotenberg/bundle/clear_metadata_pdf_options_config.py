"""The defaults of every builder clearing the metadata of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ClearMetadataPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["ClearMetadataPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ClearMetadataPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder clearing the metadata of each PDF.

    Set on each builder ``pdf().clear_metadata()`` makes, before the code making it sets anything.
    """

    builder_class = ClearMetadataPdfBuilder

    drop_signatures: bool | None = None

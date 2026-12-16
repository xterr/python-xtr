"""The defaults of every builder embedding a file in each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import AttachPdfBuilder
from xtr_gotenberg.enumeration import AttachmentRelationship

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["AttachPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class AttachPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder embedding a file in each PDF.

    Set on each builder ``pdf().attach()`` makes, before the code making it sets anything.
    """

    builder_class = AttachPdfBuilder

    relationship: AttachmentRelationship | None = None

"""The defaults of every builder writing out the files embedded in each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ExtractAttachmentsPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["ExtractAttachmentsPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ExtractAttachmentsPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder writing out the files embedded in each PDF.

    Set on each builder ``pdf().extract_attachments()`` makes, before the code making it sets
    anything.
    """

    builder_class = ExtractAttachmentsPdfBuilder

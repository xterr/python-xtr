"""The defaults of every builder listing the files embedded in each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ListAttachmentsPdfBuilder

from ._pdf_read_options_config import PdfReadOptionsConfig

__all__ = ["ListAttachmentsPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ListAttachmentsPdfOptionsConfig(PdfReadOptionsConfig):
    """The defaults of every builder listing the files embedded in each PDF.

    Set on each builder ``pdf().list_attachments()`` makes, before the code making it sets anything.
    """

    builder_class = ListAttachmentsPdfBuilder

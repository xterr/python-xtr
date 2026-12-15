"""The defaults of every builder merging PDFs into one."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import MergePdfBuilder
from xtr_gotenberg.value_object import FileBookmarks

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["MergePdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class MergePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder merging PDFs into one.

    Set on each builder ``pdf().merge()`` makes, before the code making it sets anything.
    """

    builder_class = MergePdfBuilder

    file_bookmarks: FileBookmarks | None = None
    drop_signatures: bool | None = None

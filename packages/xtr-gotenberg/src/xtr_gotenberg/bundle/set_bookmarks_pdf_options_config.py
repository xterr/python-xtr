"""The defaults of every builder replacing the outline of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import SetBookmarksPdfBuilder

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["SetBookmarksPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetBookmarksPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder replacing the outline of each PDF.

    Set on each builder ``pdf().set_bookmarks()`` makes, before the code making it sets anything.
    """

    builder_class = SetBookmarksPdfBuilder

"""The defaults of every builder reading the metadata of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ReadMetadataPdfBuilder

from ._pdf_read_options_config import PdfReadOptionsConfig

__all__ = ["ReadMetadataPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ReadMetadataPdfOptionsConfig(PdfReadOptionsConfig):
    """The defaults of every builder reading the metadata of each PDF.

    Set on each builder ``pdf().read_metadata()`` makes, before the code making it sets anything.
    """

    builder_class = ReadMetadataPdfBuilder

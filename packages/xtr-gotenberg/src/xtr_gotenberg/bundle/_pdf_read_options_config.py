"""The defaults of every builder reading what the PDFs it is given hold."""

from __future__ import annotations

from dataclasses import dataclass

from xtr_gotenberg.enumeration import FileOrder
from xtr_gotenberg.value_object import DownloadFrom

from ._builder_options_config import BuilderOptionsConfig

__all__ = ["PdfReadOptionsConfig"]


@dataclass(frozen=True, slots=True, kw_only=True)
class PdfReadOptionsConfig(BuilderOptionsConfig):
    """The defaults of every builder reading what the PDFs it is given hold.

    The files Gotenberg downloads, and the order the PDFs are read in. Gotenberg answers a
    read at once, so there is no webhook to configure.
    """

    download_from: tuple[DownloadFrom, ...] | None = None
    file_order: FileOrder | None = None

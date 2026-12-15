"""The defaults of every builder running a PDF operation on the PDFs it is given."""

from __future__ import annotations

from dataclasses import dataclass

from xtr_gotenberg.enumeration import FileOrder
from xtr_gotenberg.value_object import DownloadFrom

from ._builder_options_config import BuilderOptionsConfig

__all__ = ["PdfOperationOptionsConfig"]


@dataclass(frozen=True, slots=True, kw_only=True)
class PdfOperationOptionsConfig(BuilderOptionsConfig):
    """The defaults of every builder running a PDF operation on the PDFs it is given.

    The webhook the result goes to, the files Gotenberg downloads, and the order the PDFs are
    worked on in; a builder adds the options of its operation.
    """

    webhook_configuration: str | None = None
    download_from: tuple[DownloadFrom, ...] | None = None
    file_order: FileOrder | None = None

"""Translations written as CSV rows."""

from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING, final, override

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["CsvFileDumper"]


@final
class CsvFileDumper(FileDumper):
    r"""Writes a domain as rows of two fields, the message id then its text.

    Fields are separated by ``;`` and enclosed in ``"`` when they need to be, unless
    :meth:`set_csv_control` says otherwise. Rows end with ``"\\n"``.
    """

    __slots__: tuple[str, ...] = ("_delimiter", "_enclosure")

    def __init__(self) -> None:
        """Write ``;``-separated fields enclosed in ``"``."""
        super().__init__()
        self._delimiter = ";"
        self._enclosure = '"'

    def set_csv_control(self, delimiter: str = ";", enclosure: str = '"') -> None:
        """Set the character between fields and the one a field is enclosed in.

        Args:
            delimiter: One character separating the fields of a row.
            enclosure: One character quoting a field; doubled inside one, it stands for itself.
        """
        self._delimiter = delimiter
        self._enclosure = enclosure

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        output = io.StringIO()
        writer = csv.writer(
            output, delimiter=self._delimiter, quotechar=self._enclosure, lineterminator="\n"
        )
        writer.writerows(messages.all(domain).items())
        return output.getvalue()

    @override
    def _get_extension(self) -> str:
        return "csv"

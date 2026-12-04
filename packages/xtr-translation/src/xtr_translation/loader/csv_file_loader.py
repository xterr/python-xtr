"""Translations stored as CSV rows."""

from __future__ import annotations

import csv
import io
from typing import TYPE_CHECKING, final, override

from xtr_translation.exception import InvalidResourceError

from .file_loader import FileLoader

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["CsvFileLoader"]

# A row holds a message id and its text, nothing more and nothing less.
_FIELDS = 2


@final
class CsvFileLoader(FileLoader):
    """Loads rows of two fields, the message id then its text.

    A row whose id starts with ``#`` is a comment; a row of any other length is skipped. Fields
    are separated by ``;`` and enclosed in ``"`` unless :meth:`set_csv_control` says otherwise;
    a quoted field may span lines, and spaces after a separator are ignored.
    """

    __slots__: tuple[str, ...] = ("_delimiter", "_enclosure")

    def __init__(self) -> None:
        """Read ``;``-separated fields enclosed in ``"``."""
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
    def _load_resource(self, path: Path) -> object:
        rows = csv.reader(
            io.StringIO(self._read_text(path, newline=""), newline=""),
            delimiter=self._delimiter,
            quotechar=self._enclosure,
            skipinitialspace=True,
            strict=True,
        )
        try:
            return {
                row[0]: row[1] for row in rows if len(row) == _FIELDS and not row[0].startswith("#")
            }
        except csv.Error as error:
            msg = f'Unable to load file "{path}": {error}.'
            raise InvalidResourceError(msg) from error

"""Translations stored as a gettext PO file."""

# The parsing follows code copyright (c) 2010, Union of RAD (Lithium) and (c) 2012,
# Clemens Tolboom; their copyright lines are in this package's LICENSE.

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import TYPE_CHECKING, final, override

from xtr_translation.exception import InvalidResourceError

from ._c_escapes import strip_c_slashes
from .file_loader import FileLoader

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["PoFileLoader"]

# What a line is trimmed of before it is read.
_BLANKS = " \t\n\r\0\x0b"

# Two digits are plenty for the forms of any language, and bound the ``-`` filling a file with
# a form missing gets: one line can never make the loader build millions of forms.
_PLURAL_FORM = re.compile(r'msgstr\[(\d{1,2})\]\s*"(.*)"', re.DOTALL)


@dataclass(slots=True)
class _Entry:
    ids: dict[str, str] = field(default_factory=dict[str, str])
    translated: str | dict[int, str] | None = None
    context: str | None = None
    flags: list[str] = field(default_factory=list[str])


@final
class PoFileLoader(FileLoader):
    """Loads the messages of a gettext PO file.

    Each entry's ``msgid`` is the message id and its ``msgstr`` the text. An entry with plural
    forms loads as one message: ``msgid|msgid_plural`` translated by its ``msgstr[n]`` forms
    joined with ``|``, a form missing from the file standing as ``-``. C-style escapes in ids
    and texts are read. Entries flagged ``fuzzy`` are skipped, as is the header (the entry with
    an empty id); comments are ignored, and a ``msgctxt`` context is read but not kept, so two
    entries differing only by context load as one message.

    Entries are usually separated by blank lines; a flag line, a context or a new ``msgid``
    also starts a new entry. A quoted string left open is refused.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def _load_resource(self, path: Path) -> object:
        reader = _Reader(path)
        for number, line in enumerate(self._read_text(path).split("\n"), start=1):
            reader.read(number, line.strip(_BLANKS))
        reader.save()
        return reader.messages


class _Reader:
    """The entry being read, and the messages read so far."""

    __slots__: tuple[str, ...] = ("_entry", "_path", "messages")

    def __init__(self, path: Path) -> None:
        self._path: Path = path
        self._entry: _Entry = _Entry()
        self.messages: dict[str, str] = {}

    def read(self, number: int, line: str) -> None:
        """Read one line, trimmed, of the file; ``number`` counts from 1."""
        if not line:
            self.save()
        elif line.startswith("#,"):
            # Flags belong to the entry that follows, so the one read so far ends here.
            self._end_translated()
            self._entry.flags = [flag.strip(_BLANKS) for flag in line[2:].split(",")]
        elif line.startswith('msgctxt "'):
            self._end_translated()
            self._entry.context = self._quoted(number, line, len("msgctxt "))
        elif line.startswith('msgid "'):
            if self._entry.ids:
                self.save()
            self._entry.ids["singular"] = self._quoted(number, line, len("msgid "))
        else:
            self._read_string(number, line)

    def _read_string(self, number: int, line: str) -> None:
        """Read a line adding to the current entry's id or text."""
        entry = self._entry
        if line.startswith('msgstr "'):
            entry.translated = self._quoted(number, line, len("msgstr "))
        elif line.startswith('"'):
            self._continue(self._quoted(number, line, 0))
        elif line.startswith('msgid_plural "'):
            entry.ids["plural"] = self._quoted(number, line, len("msgid_plural "))
        elif line.startswith("msgstr["):
            form = _PLURAL_FORM.fullmatch(line)
            if form is None:
                msg = f'Unable to read line {number} of "{self._path}": not a plural form.'
                raise InvalidResourceError(msg)
            if not isinstance(entry.translated, dict):
                entry.translated = {}
            entry.translated[int(form[1])] = form[2]

    def save(self) -> None:
        """End the entry read so far, keeping its message unless it is fuzzy."""
        if "fuzzy" not in self._entry.flags:
            self._add(self._entry)
        self._entry = _Entry()

    def _end_translated(self) -> None:
        """End the entry read so far once it has a text."""
        if self._entry.translated is not None:
            self.save()

    def _continue(self, text: str) -> None:
        """Append ``text`` to the string the previous line opened."""
        entry = self._entry
        if isinstance(entry.translated, dict):
            last = next(reversed(entry.translated))
            entry.translated[last] += text
        elif entry.translated is not None:
            entry.translated += text
        elif entry.ids:
            last_id = next(reversed(entry.ids))
            entry.ids[last_id] += text
        else:
            entry.context = (entry.context or "") + text

    def _add(self, entry: _Entry) -> None:
        singular = entry.ids.get("singular")
        if not singular:
            return
        message_id = self._unescape(singular)
        plural = entry.ids.get("plural")
        if plural is not None:
            message_id += "|" + self._unescape(plural)
        match entry.translated:
            case None:
                forms: dict[int, str] = {}
            case str():
                forms = {0: entry.translated}
            case dict():
                forms = entry.translated
        last = max(forms, default=0)
        text = "|".join(forms.get(index, "-") for index in range(last + 1))
        self.messages[message_id] = self._unescape(text)

    def _quoted(self, number: int, line: str, start: int) -> str:
        """Return the string quoted from ``start`` to the end of ``line``."""
        if len(line) < start + 2 or not line.endswith('"'):
            msg = f'Unable to read line {number} of "{self._path}": the string is not closed.'
            raise InvalidResourceError(msg)
        return line[start + 1 : -1]

    def _unescape(self, text: str) -> str:
        try:
            return strip_c_slashes(text.encode()).decode()
        except UnicodeDecodeError as error:
            msg = f'The file "{self._path}" holds text that is not UTF-8 once unescaped: {error}.'
            raise InvalidResourceError(msg) from error

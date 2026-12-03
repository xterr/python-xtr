"""Translations stored as INI keys."""

from __future__ import annotations

import configparser
from typing import TYPE_CHECKING, final, override

from xtr_translation.exception import InvalidResourceError

from .file_loader import FileLoader

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["IniFileLoader"]

# A section header spans one line, so no file can name a section this: every section the file
# has, ``[DEFAULT]`` included, stays an ordinary one.
_NO_DEFAULT_SECTION = "\n"


@final
class IniFileLoader(FileLoader):
    r"""Loads ``id = text`` lines, a ``[section]`` prefixing the ids below it with its name.

    Keys keep their case and ``%`` is read as written. A text in double quotes loses them,
    and ``\"`` inside stands for a quote. Lines starting with ``;`` or ``#`` are comments; when
    a key or a section comes twice, the last one wins.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def _load_resource(self, path: Path) -> object:
        parser = _CaseKeepingParser(
            interpolation=None,
            allow_unnamed_section=True,
            strict=False,
            delimiters=("=",),
            comment_prefixes=(";", "#"),
            default_section=_NO_DEFAULT_SECTION,
        )
        text = self._read_text(path)
        try:
            parser.read_string(text, str(path))
            messages: dict[str, object] = {}
            # The keys above the first header come back under a marker object, not a name.
            sections: list[object] = parser.sections()
            for section in sections:
                if section is configparser.UNNAMED_SECTION:
                    messages.update(_values(parser.items(configparser.UNNAMED_SECTION)))
                elif isinstance(section, str):
                    messages[section] = _values(parser.items(section))
        except (configparser.Error, ValueError) as error:
            msg = f'Unable to load file "{path}".'
            raise InvalidResourceError(msg) from error
        return messages


class _CaseKeepingParser(configparser.ConfigParser):
    """Keeps a key as written, where the default parser lowercases it."""

    @override
    def optionxform(self, optionstr: str) -> str:
        return optionstr


def _values(items: list[tuple[str, str]]) -> dict[str, str]:
    return {key: _unquote(value) for key, value in items}


def _unquote(value: str) -> str:
    """Strip the double quotes enclosing ``value`` and unescape the quotes inside.

    Raises:
        ValueError: If ``value`` opens a quote it does not close.
    """
    if not value.startswith('"'):
        return value
    if len(value) == 1 or not value.endswith('"'):
        msg = f"Unterminated quoted value: {value}"
        raise ValueError(msg)
    return value[1:-1].replace('\\"', '"')

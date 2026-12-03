"""The files an extractor reads, out of what it is given."""

from __future__ import annotations

from abc import ABCMeta, abstractmethod
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING

from xtr_translation.exception import InvalidArgumentError

if TYPE_CHECKING:
    from collections.abc import Iterable

__all__ = ["AbstractFileExtractor"]


class AbstractFileExtractor(metaclass=ABCMeta):
    """Turns what an extractor is given — a file, a directory, several files — into files.

    A subclass says which files it reads and how it finds them in a directory.
    """

    __slots__: tuple[str, ...] = ()

    def _extract_files(
        self, resource: str | PathLike[str] | Iterable[str | PathLike[str]]
    ) -> list[Path]:
        """Return the files to read out of ``resource``.

        A single path names a file, read when the extractor reads its kind, or a directory,
        searched through. Several paths name files only: those of a kind the extractor does not
        read are left out.

        Raises:
            InvalidArgumentError: If a single path names nothing, or one of several paths names
                no file although the extractor reads files of its kind.
        """
        if isinstance(resource, str | PathLike):
            path = Path(resource)
            if path.is_file():
                return [path] if self._can_be_extracted(path) else []
            if not path.is_dir():
                raise InvalidArgumentError(f'The "{path}" file or directory does not exist.')
            return list(self._extract_from_directory(path))
        files = (Path(file) for file in resource)
        return [file for file in files if self._can_be_extracted(file)]

    def _is_file(self, file: Path) -> bool:
        """Return true when ``file`` is a file.

        Raises:
            InvalidArgumentError: If it is not, so a file asked for by name is never left out
                without a word.
        """
        if not file.is_file():
            raise InvalidArgumentError(f'The "{file}" file does not exist.')
        return True

    @abstractmethod
    def _can_be_extracted(self, file: Path) -> bool:
        """Return true when ``file`` is of the kind the extractor reads."""

    @abstractmethod
    def _extract_from_directory(self, directory: Path) -> Iterable[Path]:
        """Return the files of the kind the extractor reads found under ``directory``."""

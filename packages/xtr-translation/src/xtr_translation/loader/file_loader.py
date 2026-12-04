"""What the loaders reading a local file share."""

from __future__ import annotations

import re
from abc import ABCMeta, abstractmethod
from collections.abc import Mapping
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, cast, override

from xtr_translation.exception import InvalidResourceError, NotFoundResourceError

from .array_loader import ArrayLoader

if TYPE_CHECKING:
    from xtr_translation.message_catalogue import MessageCatalogue

__all__ = ["FileLoader"]

# A URL names a stream some handler would have to fetch; a loader reads local files only.
_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")


class FileLoader(ArrayLoader, metaclass=ABCMeta):
    """Reads one local file, parses it into nested messages, and loads those.

    A format implements :meth:`_load_resource`; finding the file, flattening what it parsed and
    recording the file on the catalogue happen here. The catalogue keeps the file's resolved
    path, so a cache of translations can tell when it changes.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def load(self, resource: object, locale: str, domain: str = "messages") -> MessageCatalogue:
        """Read the file at ``resource`` into a new catalogue.

        Raises:
            InvalidResourceError: If ``resource`` is not the path of a local file, or the file
                does not hold a mapping of messages.
            NotFoundResourceError: If there is no file at ``resource``, or it cannot be opened.
        """
        if not isinstance(resource, str | PathLike) or (
            isinstance(resource, str) and _URL.match(resource)
        ):
            msg = f'This is not a local file "{resource}".'
            raise InvalidResourceError(msg)
        path = Path(cast("str | PathLike[str]", resource))
        if not path.is_file():
            msg = f'File "{path}" not found.'
            raise NotFoundResourceError(msg)
        messages = self._load_resource(path)
        if messages is None:
            messages = {}
        if not isinstance(messages, Mapping):
            msg = f'Unable to load file "{path}".'
            raise InvalidResourceError(msg)
        catalogue = self._build_catalogue(cast("Mapping[object, object]", messages), locale, domain)
        catalogue.add_resource(path.resolve())
        return catalogue

    @abstractmethod
    def _load_resource(self, path: Path) -> object:
        """Parse the file at ``path``.

        Returns:
            The messages, possibly nested, as a mapping; ``None`` when the file holds none.
            Anything else is refused as a file that cannot be loaded.

        Raises:
            InvalidResourceError: If the file's content is not valid in the format.
        """

    @staticmethod
    def _read_text(path: Path, newline: str | None = None) -> str:
        r"""Return the content of ``path`` decoded as UTF-8, without a leading byte order mark.

        Args:
            path: The file to read.
            newline: How line endings are read, as :func:`open` takes it: by default every
                ending reads as ``"\n"``; ``""`` keeps them as written.

        Raises:
            NotFoundResourceError: If the file cannot be opened.
            InvalidResourceError: If the content is not UTF-8.
        """
        try:
            return path.read_text(encoding="utf-8-sig", newline=newline)
        except UnicodeDecodeError as error:
            msg = f'The file "{path}" is not UTF-8 text: {error}.'
            raise InvalidResourceError(msg) from error
        except OSError as error:
            msg = f'Error opening file "{path}".'
            raise NotFoundResourceError(msg) from error

"""Translations stored as a JSON object."""

from __future__ import annotations

import json
from collections.abc import Mapping
from typing import TYPE_CHECKING, cast, final, override

from xtr_translation.exception import InvalidResourceError

from .file_loader import FileLoader

if TYPE_CHECKING:
    from pathlib import Path

__all__ = ["JsonFileLoader"]


@final
class JsonFileLoader(FileLoader):
    """Loads a JSON object, nested objects giving dotted message ids.

    An empty file holds no messages; any other document must be an object.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def _load_resource(self, path: Path) -> object:
        text = self._read_text(path)
        if not text:
            return None
        try:
            messages = cast("object", json.loads(text))
        except json.JSONDecodeError as error:
            msg = f"Error parsing JSON: {error}"
            raise InvalidResourceError(msg) from error
        except RecursionError as error:
            # The decoder recurses once per nesting level and gives up on a document nested
            # deeper than the stack allows.
            msg = "Error parsing JSON: Maximum stack depth exceeded"
            raise InvalidResourceError(msg) from error
        if messages is None or not isinstance(messages, Mapping):
            # A document of ``null`` is no empty file: only a JSON object holds messages.
            msg = f'Unable to load file "{path}".'
            raise InvalidResourceError(msg)
        return cast("Mapping[object, object]", messages)

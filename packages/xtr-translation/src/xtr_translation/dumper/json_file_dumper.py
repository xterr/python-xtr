"""Translations written as a JSON object."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, final, override

from xtr_translation.exception import InvalidArgumentError

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["JsonFileDumper"]


@final
class JsonFileDumper(FileDumper):
    """Writes a domain as one flat JSON object of message texts keyed by id.

    Options:
        path: The directory the files are written under (required).
        indent: Spaces to indent nested lines by, ``4`` by default; ``None`` writes one line.
        ensure_ascii: Whether to escape every character beyond ASCII, ``False`` by default.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        settings = options or {}
        indent = settings.get("indent", 4)
        if indent is not None and (not isinstance(indent, int) or isinstance(indent, bool)):
            msg = f"The indent option must be a number of spaces or None, got {indent!r}."
            raise InvalidArgumentError(msg)
        ensure_ascii = settings.get("ensure_ascii", False)
        if not isinstance(ensure_ascii, bool):
            msg = f"The ensure_ascii option must be a bool, got {ensure_ascii!r}."
            raise InvalidArgumentError(msg)
        return json.dumps(messages.all(domain), indent=indent, ensure_ascii=ensure_ascii)

    @override
    def _get_extension(self) -> str:
        return "json"

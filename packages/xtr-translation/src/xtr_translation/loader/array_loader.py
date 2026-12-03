"""Translations handed over in memory."""

from __future__ import annotations

from collections.abc import Iterator, Mapping
from typing import cast, override

from xtr_translation.exception import InvalidResourceError
from xtr_translation.message_catalogue import MessageCatalogue

from .loader_interface import LoaderInterface

__all__ = ["ArrayLoader"]

type _Entries = Iterator[tuple[object, object]]


class ArrayLoader(LoaderInterface):
    """Loads messages from a mapping, joining the keys of nested mappings with dots.

    ``{"form": {"submit": "Send"}}`` loads as the message ``form.submit``. A list nests the same
    way, keyed by position; a ``None`` value is skipped and a number stands for its text.

    The catalogue records that it was read from no file, so a cache of translations knows it
    cannot tell when this resource changes.

    Example:
        >>> ArrayLoader().load({"form": {"submit": "Send"}}, "en").all("messages")
        {'form.submit': 'Send'}
    """

    __slots__: tuple[str, ...] = ()

    @override
    def load(self, resource: object, locale: str, domain: str = "messages") -> MessageCatalogue:
        if not isinstance(resource, Mapping):
            msg = f"Translations in memory must be a mapping, got {type(resource).__name__}."
            raise InvalidResourceError(msg)
        catalogue = self._build_catalogue(cast("Mapping[object, object]", resource), locale, domain)
        catalogue.add_resource(None)
        return catalogue

    @staticmethod
    def _build_catalogue(
        messages: Mapping[object, object], locale: str, domain: str
    ) -> MessageCatalogue:
        """Return a catalogue holding ``messages``, flattened, in ``domain``."""
        catalogue = MessageCatalogue(locale)
        catalogue.add(_flatten(messages), domain)
        return catalogue


def _flatten(messages: Mapping[object, object]) -> dict[str, str]:
    """Join nested keys with dots, depth first in the order they come.

    The walk keeps its own stack: a file nested deeper than the interpreter's recursion limit
    still loads.
    """
    flat: dict[str, str] = {}
    stack: list[tuple[str, _Entries]] = [("", iter(messages.items()))]
    while stack:
        prefix, entries = stack[-1]
        entry = next(entries, None)
        if entry is None:
            _ = stack.pop()
            continue
        key, value = entry
        message_id = f"{prefix}{key}"
        if value is None:
            continue
        if isinstance(value, str):
            flat[message_id] = value
        elif isinstance(value, Mapping):
            nested = cast("Mapping[object, object]", value)
            stack.append((f"{message_id}.", iter(nested.items())))
        elif isinstance(value, list | tuple):
            items = cast("list[object] | tuple[object, ...]", value)
            stack.append((f"{message_id}.", iter(enumerate(items))))
        elif isinstance(value, int | float) and not isinstance(value, bool):
            flat[message_id] = str(value)
        else:
            msg = f'The message "{message_id}" is a {type(value).__name__}, not text.'
            raise InvalidResourceError(msg)
    return flat

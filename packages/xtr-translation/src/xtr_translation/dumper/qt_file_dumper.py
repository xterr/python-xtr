"""Translations written as a Qt TS document."""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, cast, final, override
from xml.sax.saxutils import escape

from xtr_translation.metadata_aware_interface import MetadataAwareInterface

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["QtFileDumper"]

# A carriage return in text would read back as a plain line end; written as a reference it stays.
_TEXT_ENTITIES = {"\r": "&#13;"}
# Whitespace in an attribute value reads back as a space unless written as a reference.
_ATTRIBUTE_ENTITIES = {'"': "&quot;", "\t": "&#9;", "\n": "&#10;", "\r": "&#13;"}


@final
class QtFileDumper(FileDumper):
    """Writes a domain as one ``<context>`` named after it, one ``<message>`` per id.

    A message's ``sources`` metadata — one ``file`` or ``file:line`` string, or a list of them —
    becomes its ``<location>`` elements, so a translation tool can show where it is used.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        lines = [
            '<?xml version="1.0" encoding="utf-8"?>',
            "<TS>",
            "  <context>",
            f"    {_element('name', domain)}",
        ]
        for source, target in messages.all(domain).items():
            lines.append("    <message>")
            for location in _locations(messages, source, domain):
                filename, separator, line = location.partition(":")
                attributes = f' filename="{_attribute(filename)}"'
                if separator:
                    attributes += f' line="{_attribute(line)}"'
                lines.append(f"      <location{attributes}/>")
            lines.extend(
                (
                    f"      {_element('source', source)}",
                    f"      {_element('translation', target)}",
                    "    </message>",
                )
            )
        lines.extend(("  </context>", "</TS>", ""))
        return "\n".join(lines)

    @override
    def _get_extension(self) -> str:
        return "ts"


def _locations(messages: MessageCatalogueInterface, source: str, domain: str) -> list[str]:
    """Return where the message is used, as its ``sources`` metadata lists it."""
    if not isinstance(messages, MetadataAwareInterface):
        return []
    metadata = messages.get_metadata(source, domain)
    if not isinstance(metadata, Mapping):
        return []
    sources = cast("Mapping[object, object]", metadata).get("sources")
    if sources is None:
        return []
    if isinstance(sources, list | tuple):
        return [str(location) for location in cast("list[object] | tuple[object, ...]", sources)]
    return [str(sources)]


def _element(tag: str, text: str) -> str:
    """Return the element ``tag`` holding ``text``, written empty when there is none."""
    if not text:
        return f"<{tag}/>"
    return f"<{tag}>{escape(text, _TEXT_ENTITIES)}</{tag}>"


def _attribute(value: str) -> str:
    return escape(value, _ATTRIBUTE_ENTITIES)

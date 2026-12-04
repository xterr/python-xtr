"""Translations written as an XLIFF 1.2 or 2.0 document."""

from __future__ import annotations

import base64
import hashlib
import re
from collections.abc import Mapping
from typing import TYPE_CHECKING, cast, final, override

from xtr_translation.catalogue_metadata_aware_interface import CatalogueMetadataAwareInterface
from xtr_translation.exception import InvalidArgumentError
from xtr_translation.message_catalogue_interface import INTL_DOMAIN_SUFFIX
from xtr_translation.metadata_aware_interface import MetadataAwareInterface

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from collections.abc import Iterable

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["XliffFileDumper"]

_TOOL_INFO = {"tool-id": "xtr-translation", "tool-name": "xtr-translation"}
_NEEDS_CDATA = re.compile(r"[&<>]")
_TEXT_ESCAPES = str.maketrans({"&": "&amp;", "<": "&lt;", ">": "&gt;", "\r": "&#13;"})
_ATTRIBUTE_ESCAPES = str.maketrans(
    {
        "&": "&amp;",
        "<": "&lt;",
        ">": "&gt;",
        '"': "&quot;",
        "\n": "&#10;",
        "\r": "&#13;",
        "\t": "&#9;",
    }
)
# A unit is named after its id only when the id is short enough to read as a name.
_MAX_NAME_BYTES = 80


@final
class XliffFileDumper(FileDumper):
    """Writes a domain as an XLIFF document, with the metadata of its messages.

    Each message is a unit whose id is derived from the message id, so dumping the same
    messages twice gives the same document. A text holding ``&``, ``<`` or ``>`` is written as
    a CDATA section, so a translator reads it as it is.

    A message whose ``source`` metadata is text has it written as the unit's source, the
    message id staying in ``resname`` (1.2) or ``name`` (2.0). A 2.0 unit whose id is too long
    for a name keeps the id as its source, since that is where a reader finds it.

    Options:
        path: The directory the files are written under (required by :meth:`dump`).
        xliff_version: ``"1.2"`` (the default) or ``"2.0"``.
        default_locale: The locale the message ids are written in, ``"en"`` by default.
        tool_info: Attributes of the 1.2 header's ``tool`` element, merged over the defaults.
    """

    __slots__: tuple[str, ...] = ("_extension",)

    def __init__(self, extension: str = "xlf") -> None:
        """Write files ending in ``extension``, ``xlf`` by default; ``xliff`` is the other usual."""
        super().__init__()
        self._extension = extension

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        settings = options or {}
        version = _string_option(settings, "xliff_version", "1.2")
        default_locale = _string_option(settings, "default_locale", "en")
        if version == "1.2":
            tool_info = settings.get("tool_info", {})
            if not isinstance(tool_info, Mapping) or not all(
                isinstance(value, str) for value in cast("Mapping[str, object]", tool_info).values()
            ):
                raise InvalidArgumentError(
                    f"The tool_info option must map attribute names to text, got {tool_info!r}."
                )
            tool = {**_TOOL_INFO, **cast("Mapping[str, str]", tool_info)}
            return _xliff1(messages, domain, default_locale, tool)
        if version == "2.0":
            return _xliff2(messages, domain, default_locale)
        raise InvalidArgumentError(f'No support implemented for dumping XLIFF version "{version}".')

    @override
    def _get_extension(self) -> str:
        return self._extension


def _xliff1(
    messages: MessageCatalogueInterface, domain: str, default_locale: str, tool: Mapping[str, str]
) -> str:
    lines = [
        '<?xml version="1.0" encoding="utf-8"?>',
        '<xliff xmlns="urn:oasis:names:tc:xliff:document:1.2" version="1.2">',
        "  <file"
        + _attributes(
            [
                ("source-language", default_locale.replace("_", "-")),
                ("target-language", messages.get_locale().replace("_", "-")),
                ("datatype", "plaintext"),
                ("original", "file.ext"),
            ]
        )
        + ">",
        "    <header>",
        f"      <tool{_attributes(tool.items())}/>",
    ]
    properties = _catalogue_metadata(messages, domain)
    if properties:
        lines.append("      <prop-group>")
        lines.extend(
            f'        <prop prop-type="{_attribute(key)}">{_escape(str(value))}</prop>'
            for key, value in properties.items()
        )
        lines.append("      </prop-group>")
    lines.append("    </header>")
    translations = messages.all(domain)
    if not translations:
        lines.append("    <body/>")
    else:
        lines.append("    <body>")
    for source, target in translations.items():
        metadata = _metadata(messages, source, domain)
        lines.extend(
            (
                f"      <trans-unit{_attributes([('id', _unit_id(source)), ('resname', source)])}>",
                f"        <source>{_escape(_source_text(metadata, source))}</source>",
                _target(metadata, target),
            )
        )
        for note in _notes(metadata):
            if "content" not in note:
                continue
            attributes = [(name, note[name]) for name in ("priority", "from") if name in note]
            lines.append(
                f"        <note{_attributes(attributes)}>{_escape(str(note['content']))}</note>"
            )
        lines.append("      </trans-unit>")
    if translations:
        lines.append("    </body>")
    lines.extend(("  </file>", "</xliff>", ""))
    return "\n".join(lines)


def _xliff2(messages: MessageCatalogueInterface, domain: str, default_locale: str) -> str:
    locale = messages.get_locale()
    meta = _catalogue_metadata(messages, domain)
    root: list[tuple[str, object]] = [
        ("xmlns", "urn:oasis:names:tc:xliff:document:2.0"),
        ("version", "2.0"),
        ("srcLang", default_locale.replace("_", "-")),
        ("trgLang", locale.replace("_", "-")),
    ]
    if meta:
        root.append(("xmlns:mda", "urn:oasis:names:tc:xliff:metadata:2.0"))
    file_id = f"{domain.removesuffix(INTL_DOMAIN_SUFFIX)}.{locale}"
    translations = messages.all(domain)
    lines = ['<?xml version="1.0" encoding="utf-8"?>', f"<xliff{_attributes(root)}>"]
    if not meta and not translations:
        lines.extend((f'  <file id="{_attribute(file_id)}"/>', "</xliff>", ""))
        return "\n".join(lines)
    lines.append(f'  <file id="{_attribute(file_id)}">')
    if meta:
        lines.extend(("    <mda:metadata>", "      <mda:metaGroup>"))
        lines.extend(
            f'        <mda:meta type="{_attribute(key)}">{_escape(str(value))}</mda:meta>'
            for key, value in meta.items()
        )
        lines.extend(("      </mda:metaGroup>", "    </mda:metadata>"))
    for source, target in translations.items():
        metadata = _metadata(messages, source, domain)
        unit: list[tuple[str, object]] = [("id", _unit_id(source))]
        named = len(source.encode()) <= _MAX_NAME_BYTES
        if named:
            unit.append(("name", source))
        source_text = _source_text(metadata, source) if named else source
        lines.append(f"    <unit{_attributes(unit)}>")
        notes = _notes(metadata)
        if notes:
            lines.append("      <notes>")
            for note in notes:
                attributes = [(name, value) for name, value in note.items() if name != "content"]
                content = _escape(str(note.get("content", "")))
                lines.append(f"        <note{_attributes(attributes)}>{content}</note>")
            lines.append("      </notes>")
        lines.extend(
            (
                f"      <segment{_attributes(_mapping(metadata, 'segment-attributes').items())}>",
                f"        <source>{_escape(source_text)}</source>",
                _target(metadata, target),
                "      </segment>",
                "    </unit>",
            )
        )
    lines.extend(("  </file>", "</xliff>", ""))
    return "\n".join(lines)


def _string_option(options: Mapping[str, object], name: str, default: str) -> str:
    value = options.get(name, default)
    if not isinstance(value, str):
        raise InvalidArgumentError(f"The {name} option must be text, got {value!r}.")
    return value


def _unit_id(source: str) -> str:
    """Return the 7-character id of the unit holding ``source``, stable from dump to dump."""
    digest = hashlib.blake2b(source.encode(), digest_size=16).digest()
    return base64.b64encode(digest).decode("ascii")[:7].translate(str.maketrans("/+", "._"))


def _metadata(
    messages: MessageCatalogueInterface, source: str, domain: str
) -> Mapping[str, object]:
    if not isinstance(messages, MetadataAwareInterface):
        return {}
    value = messages.get_metadata(source, domain)
    return cast("Mapping[str, object]", value) if isinstance(value, Mapping) else {}


def _catalogue_metadata(messages: MessageCatalogueInterface, domain: str) -> Mapping[str, object]:
    if not isinstance(messages, CatalogueMetadataAwareInterface):
        return {}
    value = messages.get_catalogue_metadata("", domain)
    return cast("Mapping[str, object]", value) if isinstance(value, Mapping) else {}


def _mapping(metadata: Mapping[str, object], key: str) -> Mapping[str, object]:
    value = metadata.get(key)
    return cast("Mapping[str, object]", value) if isinstance(value, Mapping) else {}


def _source_text(metadata: Mapping[str, object], source: str) -> str:
    value = metadata.get("source")
    return value if isinstance(value, str) else source


def _notes(metadata: Mapping[str, object]) -> list[Mapping[str, object]]:
    value = metadata.get("notes")
    if not isinstance(value, list | tuple):
        return []
    notes = cast("list[object] | tuple[object, ...]", value)
    return [cast("Mapping[str, object]", note) for note in notes if isinstance(note, Mapping)]


def _attributes(attributes: Iterable[tuple[str, object]]) -> str:
    return "".join(f' {name}="{_attribute(str(value))}"' for name, value in attributes)


def _attribute(value: str) -> str:
    return value.translate(_ATTRIBUTE_ESCAPES)


def _escape(text: str) -> str:
    return text.translate(_TEXT_ESCAPES)


def _target(metadata: Mapping[str, object], text: str) -> str:
    """Write the ``target`` element of a unit, its text as a CDATA section when it holds markup.

    A carriage return cannot survive a CDATA section, whose line endings a reader normalises,
    so such a text is escaped instead.
    """
    attributes = _attributes(_mapping(metadata, "target-attributes").items())
    if _NEEDS_CDATA.search(text) is None or "\r" in text:
        content = _escape(text)
    else:
        content = "<![CDATA[" + text.replace("]]>", "]]]]><![CDATA[>") + "]]>"
    return f"        <target{attributes}>{content}</target>"

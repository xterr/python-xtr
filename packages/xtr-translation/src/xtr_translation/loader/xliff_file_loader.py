"""Translations stored as an XLIFF 1.2 or 2.0 document."""

from __future__ import annotations

import re
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, cast, final, override

from xtr_translation.exception import (
    InvalidArgumentError,
    InvalidResourceError,
    NotFoundResourceError,
)
from xtr_translation.message_catalogue import MessageCatalogue
from xtr_translation.util.xliff_utils import (
    get_errors_as_string,
    get_version_number,
    parse_document,
    validate_schema,
)

from .loader_interface import LoaderInterface

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

__all__ = ["XliffFileLoader"]

# A URL names a stream some handler would have to fetch; a loader reads local files only.
_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")
_XLIFF_12 = "{urn:oasis:names:tc:xliff:document:1.2}"
_XLIFF_20 = "{urn:oasis:names:tc:xliff:document:2.0}"
_METADATA_20 = "{urn:oasis:names:tc:xliff:metadata:2.0}"


@final
class XliffFileLoader(LoaderInterface):
    """Loads the messages of an XLIFF document, with what it says about each of them.

    The resource is the path of a local file, or the document itself as a string starting with
    ``<?xml``. A document read from a string is recorded as no file, so a cache of translations
    knows it cannot tell when it changes. The document must be valid against the XLIFF schema
    of its version, which needs the ``xliff`` extra.

    Each message's metadata keeps what the document says about it: in 1.2 its ``source``, the
    ``original`` of its ``file``, its ``notes``, the attributes of its ``target`` and its ``id``;
    in 2.0 the attributes of its ``segment`` and ``target`` and its unit's ``notes``. The
    properties of a 1.2 file and the ``mda:meta`` entries of a 2.0 one are the domain's
    catalogue metadata.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def load(self, resource: object, locale: str, domain: str = "messages") -> MessageCatalogue:
        """Read the XLIFF document at, or in, ``resource`` into a new catalogue.

        Raises:
            InvalidResourceError: If ``resource`` is neither a local file nor a document, or the
                document is malformed, declares a document type, is no XLIFF 1.2 or 2.0 or
                breaks its schema.
            NotFoundResourceError: If there is no file at ``resource``, or it cannot be opened.
            LogicError: If the ``xliff`` extra is not installed.
        """
        if isinstance(resource, str) and resource.startswith("<?xml"):
            content: str | bytes = resource
            path = None
        else:
            path = _local_file(resource)
            try:
                content = path.read_bytes()
            except OSError as error:
                raise NotFoundResourceError(f'Error opening file "{path}".') from error
        try:
            document = parse_document(content)
        except InvalidResourceError as error:
            name = path if path is not None else resource
            raise InvalidResourceError(f'Unable to load "{name}": {error}') from error
        try:
            errors = validate_schema(document)
        except InvalidArgumentError as error:
            raise InvalidResourceError(str(error)) from error
        if errors:
            name = path if path is not None else resource
            raise InvalidResourceError(
                f'Invalid resource provided: "{name}"; Errors: {get_errors_as_string(errors)}'
            )
        catalogue = MessageCatalogue(locale)
        if get_version_number(document) == "2.0":
            _extract_xliff2(document, catalogue, domain)
        else:
            _extract_xliff1(document, catalogue, domain)
        catalogue.add_resource(path.resolve() if path is not None else None)
        return catalogue


def _local_file(resource: object) -> Path:
    """Return ``resource`` as the path of an existing local file."""
    if not isinstance(resource, str | PathLike) or (
        isinstance(resource, str) and _URL.match(resource)
    ):
        raise InvalidResourceError(f'This is not a local file "{resource}".')
    path = Path(cast("str | PathLike[str]", resource))
    if not path.exists():
        raise NotFoundResourceError(f'File "{path}" not found.')
    if not path.is_file():
        raise InvalidResourceError(f'This is neither a file nor an XLIFF string "{path}".')
    return path


def _extract_xliff1(document: Element, catalogue: MessageCatalogue, domain: str) -> None:
    for file in document.iter(f"{_XLIFF_12}file"):
        for prop in file.iter(f"{_XLIFF_12}prop"):
            catalogue.set_catalogue_metadata(prop.get("prop-type", ""), _text(prop), domain)
        for unit in file.iter(f"{_XLIFF_12}trans-unit"):
            # The schema has already required each unit's id and source.
            source_element = unit.find(f"{_XLIFF_12}source")
            source_text = _text(source_element)
            source = unit.get("resname") or source_text
            target_element = unit.find(f"{_XLIFF_12}target")
            if (
                target_element is not None
                and target_element.get("state") == "needs-translation"
                and _text(target_element) in {source, source_text}
            ):
                # An untranslated copy of the source is no translation.
                continue
            target = target_element if target_element is not None else source_element
            catalogue.set(source, _text(target), domain)
            metadata: dict[str, object] = {
                "source": source_text,
                "file": {"original": file.get("original", "")},
            }
            notes = [_note12(note) for note in unit.findall(f"{_XLIFF_12}note")]
            if notes:
                metadata["notes"] = notes
            target_attributes = _attributes(target_element)
            if target_attributes:
                metadata["target-attributes"] = target_attributes
            metadata["id"] = unit.get("id", "")
            catalogue.set_metadata(source, metadata, domain)


def _extract_xliff2(document: Element, catalogue: MessageCatalogue, domain: str) -> None:
    for meta in document.iter(f"{_METADATA_20}meta"):
        catalogue.set_catalogue_metadata(meta.get("type", ""), _text(meta), domain)
    for unit in document.iter(f"{_XLIFF_20}unit"):
        notes_element = unit.find(f"{_XLIFF_20}notes")
        for segment in unit.findall(f"{_XLIFF_20}segment"):
            source_element = segment.find(f"{_XLIFF_20}source")
            name = unit.get("name")
            source = name if name is not None else _text(source_element)
            target_element = segment.find(f"{_XLIFF_20}target")
            target = target_element if target_element is not None else source_element
            catalogue.set(source, _text(target), domain)
            metadata: dict[str, object] = {}
            segment_attributes = _attributes(segment)
            if segment_attributes:
                metadata["segment-attributes"] = segment_attributes
            target_attributes = _attributes(target_element)
            if target_attributes:
                metadata["target-attributes"] = target_attributes
            if notes_element is not None:
                metadata["notes"] = [
                    {**_attributes(note), "content": _text(note)}
                    for note in notes_element.findall(f"{_XLIFF_20}note")
                ]
            catalogue.set_metadata(source, metadata, domain)


def _note12(note: Element) -> dict[str, object]:
    entry: dict[str, object] = {"content": _text(note)}
    priority = note.get("priority")
    if priority is not None:
        # The schema has already held it to a number from 1 to 10.
        entry["priority"] = int(priority)
    origin = note.get("from")
    if origin is not None:
        entry["from"] = origin
    return entry


def _attributes(element: Element | None) -> dict[str, str]:
    """Return the attributes of ``element`` outside any namespace, such as ``xml:lang``."""
    if element is None:
        return {}
    return {key: value for key, value in element.attrib.items() if not key.startswith("{")}


def _text(element: Element | None) -> str:
    """Return the text directly inside ``element``, leaving out that of inline elements."""
    if element is None:
        return ""
    return "".join([element.text or "", *(child.tail or "" for child in element)])

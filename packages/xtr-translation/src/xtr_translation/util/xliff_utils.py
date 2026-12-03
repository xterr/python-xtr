"""Reading XLIFF documents safely, telling their version, and checking them against the schemas.

A document is parsed into :mod:`xml.etree.ElementTree` elements, every element knowing the line
and column it starts at. Document type declarations are refused outright, so no entity is ever
declared, expanded or fetched: an XLIFF file has no use for one. Checking against the XLIFF
schemas needs the ``xliff`` extra; reading does not.
"""

from __future__ import annotations

import functools
from contextlib import ExitStack
from importlib import import_module
from importlib.resources import as_file, files
from typing import TYPE_CHECKING, final
from xml.etree.ElementTree import Element, TreeBuilder
from xml.parsers.expat import ExpatError, ParserCreate

from xtr_translation.exception import InvalidArgumentError, InvalidResourceError, LogicError

if TYPE_CHECKING:
    from collections.abc import Iterable, Mapping

    from xmlschema import XMLSchema

__all__ = ["get_errors_as_string", "get_version_number", "parse_document", "validate_schema"]

_NAMESPACE_PREFIX = "urn:oasis:names:tc:xliff:document:"
_XML_NAMESPACE = "http://www.w3.org/XML/1998/namespace"
_SCHEMAS = {"1.2": "xliff-core-1.2-transitional.xsd", "2.0": "xliff-core-2.0.xsd"}
# Expat joins a namespace and a local name with this; a space can appear in neither.
_SEPARATOR = " "


@final
class _LocatedElement(Element):
    """An element remembering where it starts, so a schema error can point at it."""

    __slots__ = ("sourcecolumn", "sourceline")

    def __init__(self, tag: str, attrib: dict[str, str]) -> None:
        """Start as an element of unknown position; the parser sets where it starts."""
        super().__init__(tag, attrib)
        self.sourceline = -1
        self.sourcecolumn = -1


class _DocumentTypeError(Exception):
    """Raised from inside the parser to stop it at a document type declaration."""


def parse_document(content: str | bytes) -> Element:
    """Parse an XML document into its root element.

    Bytes are decoded as the document declares; a string is read as it is, whatever encoding
    its XML declaration names.

    Raises:
        InvalidResourceError: If the content is not well-formed XML, or declares a document type.
    """
    builder = TreeBuilder(element_factory=_LocatedElement)
    parser = ParserCreate(
        encoding="utf-8" if isinstance(content, str) else None, namespace_separator=_SEPARATOR
    )

    def start(name: str, attributes: dict[str, str]) -> None:
        element = builder.start(_qualified(name), {_qualified(k): v for k, v in attributes.items()})
        if isinstance(element, _LocatedElement):
            element.sourceline = parser.CurrentLineNumber
            element.sourcecolumn = parser.CurrentColumnNumber + 1

    def end(name: str) -> None:
        _ = builder.end(_qualified(name))

    def refuse(*_: object) -> None:
        raise _DocumentTypeError

    parser.StartElementHandler = start
    parser.EndElementHandler = end
    parser.CharacterDataHandler = builder.data
    # Refused where it starts: before any entity it declares is read, let alone expanded.
    parser.StartDoctypeDeclHandler = refuse
    try:
        data = content.encode() if isinstance(content, str) else content
        # The flag saying this is all the data is positional only.
        _ = parser.Parse(data, True)  # noqa: FBT003
    except _DocumentTypeError:
        raise InvalidResourceError("Document types are not allowed.") from None
    except ExpatError as error:
        raise InvalidResourceError(str(error)) from error
    return builder.close()


def get_version_number(document: Element) -> str:
    """Return the XLIFF version of ``document``.

    The version is the ``version`` attribute of the first ``xliff`` element, else what follows
    the XLIFF prefix of its namespace; a document saying neither is taken for 1.2.

    Raises:
        InvalidArgumentError: If the ``xliff`` element has no version and its namespace is not
            an XLIFF one.
    """
    for element in document.iter():
        namespace, _, name = element.tag.removeprefix("{").rpartition("}")
        if name != "xliff":
            continue
        version = element.get("version")
        if version is not None:
            return version
        if namespace:
            if not namespace.startswith(_NAMESPACE_PREFIX):
                raise InvalidArgumentError(f'Not a valid XLIFF namespace "{namespace}".')
            return namespace.removeprefix(_NAMESPACE_PREFIX)
    return "1.2"


def validate_schema(document: Element) -> list[dict[str, str | int]]:
    """Check ``document`` against the schema of its XLIFF version.

    Returns:
        One entry per error, empty when the document is valid. Each holds ``level``,
        ``message``, ``line`` and ``column``; the position is ``-1`` when the element was not
        read by :func:`parse_document`.

    Raises:
        InvalidArgumentError: If the document's version is not 1.2 nor 2.0.
        LogicError: If the ``xliff`` extra is not installed.
    """
    version = get_version_number(document)
    if version not in _SCHEMAS:
        raise InvalidArgumentError(f'No support implemented for loading XLIFF version "{version}".')
    try:
        _ = import_module("xmlschema")
    except ImportError:
        raise LogicError(
            'Checking XLIFF files needs the xliff extra: install "xtr-translation[xliff]".'
        ) from None
    errors: list[dict[str, str | int]] = []
    for error in _schema(version).iter_errors(document):
        element = error.elem
        located = isinstance(element, _LocatedElement)
        errors.append(
            {
                "level": "ERROR",
                "message": error.reason or error.message,
                "line": element.sourceline if located else -1,
                "column": element.sourcecolumn if located else -1,
            }
        )
    return errors


def get_errors_as_string(errors: Iterable[Mapping[str, str | int]]) -> str:
    """Return ``errors``, as :func:`validate_schema` lists them, one per line."""
    return "".join(
        f"[{error['level']}] {error['message']} (line {error['line']}, column {error['column']})\n"
        for error in errors
    )


@functools.cache
def _schema(version: str) -> XMLSchema:
    """Build the schema of ``version`` once, from the copies shipped with the package.

    The XML namespace's schema the XLIFF schemas import is taken from the local copy too, and
    remote locations are blocked: checking a document never touches the network.
    """
    import xmlschema  # noqa: PLC0415 — the optional extra; validate_schema checked it is there.

    directory = files("xtr_translation").joinpath("resources", "schemas")
    with ExitStack() as stack:
        schema = stack.enter_context(as_file(directory.joinpath(_SCHEMAS[version])))
        xml = stack.enter_context(as_file(directory.joinpath("xml.xsd")))
        return xmlschema.XMLSchema(
            str(schema), locations=[(_XML_NAMESPACE, str(xml))], allow="local"
        )


def _qualified(name: str) -> str:
    """Turn expat's ``namespace local`` into ElementTree's ``{namespace}local``."""
    namespace, _, local = name.rpartition(_SEPARATOR)
    return f"{{{namespace}}}{local}" if namespace else local

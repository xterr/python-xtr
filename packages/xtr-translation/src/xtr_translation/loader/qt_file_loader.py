"""Translations stored as a Qt TS document."""

from __future__ import annotations

import re
from os import PathLike
from pathlib import Path
from typing import TYPE_CHECKING, cast, final, override
from xml.etree.ElementTree import ParseError, TreeBuilder, XMLParser

from xtr_translation.exception import InvalidResourceError, NotFoundResourceError
from xtr_translation.message_catalogue import MessageCatalogue

from .loader_interface import LoaderInterface

if TYPE_CHECKING:
    from xml.etree.ElementTree import Element

__all__ = ["QtFileLoader"]

# A URL names a stream some handler would have to fetch; a loader reads local files only.
_URL = re.compile(r"^[A-Za-z][A-Za-z0-9+.\-]*://")


class _DocumentTypeDeclaredError(Exception):
    """Raised by the tree builder as soon as the parser meets a document type declaration."""


class _TreeBuilder(TreeBuilder):
    """Builds the tree, stopping the parse at a document type declaration.

    The parser calls :meth:`doctype` when a declaration starts, before any entity it declares
    is read, so neither an entity expanding into gigabytes nor one naming an outside file is
    ever processed.
    """

    def doctype(self, name: str, pubid: str | None, system: str | None) -> None:
        del name, pubid, system
        raise _DocumentTypeDeclaredError


@final
class QtFileLoader(LoaderInterface):
    """Loads the messages of the ``<context>`` whose ``<name>`` is the domain.

    Each ``<message>`` of that context gives its ``<source>`` as id and its ``<translation>`` as
    text; a message with no translation, or an empty one, is left out. A document holding no
    context, or several, named after the domain loads no message. The document is read in the
    encoding it declares; one with a document type declaration is refused.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def load(self, resource: object, locale: str, domain: str = "messages") -> MessageCatalogue:
        """Read the context named ``domain`` from the file at ``resource``.

        Raises:
            InvalidResourceError: If ``resource`` is not the path of a local file, or the file
                is not a well-formed document without a document type declaration.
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
        root = _parse(path)
        catalogue = MessageCatalogue(locale)
        # One entry per ``<name>`` matching the domain, so a context named twice counts twice.
        contexts = [
            context
            for ts in root.iter("TS")
            for context in ts.iterfind("context")
            for name in context.iterfind("name")
            if name.text == domain
        ]
        if len(contexts) == 1:
            for message in contexts[0].iter("message"):
                source = message.find(".//source")
                translation = message.find(".//translation")
                if source is None or translation is None:
                    continue
                text = "".join(translation.itertext())
                if text:
                    catalogue.set("".join(source.itertext()), text, domain)
        catalogue.add_resource(path.resolve())
        return catalogue


def _parse(path: Path) -> Element:
    """Parse the file at ``path`` into its root element.

    Raises:
        InvalidResourceError: If the document is not well-formed or declares a document type.
        NotFoundResourceError: If the file cannot be read.
    """
    try:
        content = path.read_bytes()
    except OSError as error:
        msg = f'Error opening file "{path}".'
        raise NotFoundResourceError(msg) from error
    # The parser never fetches an external entity, and the tree builder refuses the document type
    # declaration any entity would need, so the attacks the rule warns of cannot happen here.
    parser = XMLParser(target=_TreeBuilder())  # noqa: S314 — see above.
    try:
        parser.feed(content)
        return parser.close()
    except _DocumentTypeDeclaredError as error:
        msg = f'Unable to load "{path}": a document type declaration is not allowed.'
        raise InvalidResourceError(msg) from error
    except ParseError as error:
        msg = f'Unable to load "{path}".'
        raise InvalidResourceError(msg) from error

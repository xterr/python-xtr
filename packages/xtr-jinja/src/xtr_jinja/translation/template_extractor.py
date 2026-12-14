"""The messages templates translate, found by parsing them."""

from __future__ import annotations

from collections.abc import (
    Sequence,  # noqa: TC003 — read when the container evaluates the annotations
)
from fnmatch import fnmatch
from typing import TYPE_CHECKING, Final, NoReturn, cast, final, override

import jinja2
from jinja2 import nodes
from xtr_translation import AbstractFileExtractor, ExtractorInterface

from xtr_jinja.extension.trans_tag import TransTag

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator
    from os import PathLike
    from pathlib import Path

    from xtr_translation import MessageCatalogue

__all__ = ["TemplateExtractor"]

_DEFAULT_DOMAIN: Final = "messages"

_UNDEFINED_DOMAIN: Final = "_undefined"
"""Where a message goes whose domain is only known as the template runs."""


@final
class TemplateExtractor(AbstractFileExtractor, ExtractorInterface):
    """Finds the messages templates translate, by parsing them with ``environment``.

    A message is found when it is written as text: the value of a ``trans`` filter — or text
    joined with ``~`` — the first argument of ``t()``, and the text of a ``{% trans %}`` tag.
    Its domain is the one named as text, the template's default domain, ``messages`` without
    either, and ``_undefined`` when it is computed as the template runs.

    Nothing is rendered. A template that does not parse is skipped, its messages unknown: the
    linter is what reports it. A directory is searched through every subdirectory but hidden
    ones, for the files matching ``name_patterns``.
    """

    __slots__ = ("_environment", "_name_patterns", "_prefix")

    def __init__(
        self,
        environment: jinja2.Environment,
        name_patterns: Sequence[str] = ("*.j2", "*.jinja"),
        prefix: str = "",
    ) -> None:
        """Parse templates with ``environment``, whose tags they use.

        Args:
            environment: The environment the templates are rendered by.
            name_patterns: The shell patterns a template's file name matches.
            prefix: The text put before the id of each message found, as its translation.
        """
        self._environment = environment
        self._name_patterns = tuple(name_patterns)
        self._prefix = prefix

    @override
    def extract(
        self,
        resource: str | PathLike[str] | Iterable[str | PathLike[str]],
        catalogue: MessageCatalogue,
    ) -> None:
        """Add to ``catalogue`` the messages the templates of ``resource`` translate.

        Raises:
            InvalidArgumentError: If ``resource`` names nothing, or names a template that does
                not exist.
            OSError: If a template cannot be read, or a directory listed.
        """
        for file in self._extract_files(resource):
            try:
                template = self._environment.parse(
                    file.read_text(encoding="utf-8"), filename=str(file)
                )
            except jinja2.TemplateSyntaxError:
                continue
            for message, domain in _messages_of(template):
                catalogue.set(message, self._prefix + message, domain)

    @override
    def set_prefix(self, prefix: str) -> None:
        self._prefix = prefix

    @override
    def _can_be_extracted(self, file: Path) -> bool:
        return self._is_template(file.name) and self._is_file(file)

    @override
    def _extract_from_directory(self, directory: Path) -> Iterator[Path]:
        for parent, subdirectories, names in directory.walk(on_error=_raise):
            subdirectories[:] = sorted(name for name in subdirectories if not name.startswith("."))
            for name in sorted(names):
                file = parent / name
                if not name.startswith(".") and self._is_template(name) and file.is_file():
                    yield file

    def _is_template(self, name: str) -> bool:
        return any(fnmatch(name, pattern) for pattern in self._name_patterns)


def _messages_of(template: nodes.Template) -> Iterator[tuple[str, str]]:
    """Yield each message ``template`` translates as text, with its domain, in order."""
    for node in template.find_all((nodes.Filter, nodes.Call)):
        match node:
            case nodes.Filter(name="trans"):
                found = _text(node.node), _domain(node, 1)
            case nodes.Call(node=nodes.Name(name="t")):
                found = _text(_argument(node, 0, "message")), _domain(node, 2)
            case nodes.Call() if TransTag.translates(node):
                found = _text(node.args[0]), _domain(node, None)
            case _:
                continue
        message, domain = found
        if message and message.strip():
            yield message.strip(), domain


def _argument(
    node: nodes.Filter | nodes.Call, index: int | None, keyword: str
) -> nodes.Node | None:
    """Return what ``node`` passes as ``keyword``, or at ``index``; ``None`` when nothing."""
    # The parser writes keywords there; the engine's annotation of a filter's says pairs.
    for given in cast("list[nodes.Keyword]", node.kwargs):
        if given.key == keyword:
            return given.value
    if index is not None and index < len(node.args):
        return node.args[index]
    return None


def _domain(node: nodes.Filter | nodes.Call, index: int | None) -> str:
    """Return the domain ``node`` names as its argument ``index`` or as ``domain``."""
    match _argument(node, index, "domain"):
        case None | nodes.Const(value=None):
            return _DEFAULT_DOMAIN
        case argument:
            return _text(argument) or _UNDEFINED_DOMAIN


def _text(node: nodes.Node | None) -> str | None:
    """Return the text ``node`` holds without the template running: text, or text joined."""
    match node:
        case nodes.Const(value=str() as text):
            return text
        case nodes.Concat(nodes=parts):
            texts = [_text(part) for part in parts]
            return None if None in texts else "".join(cast("list[str]", texts))
        case _:
            return None


def _raise(error: OSError) -> NoReturn:
    """Stop at a directory that cannot be listed, rather than search on as if it held nothing."""
    raise error

"""The messages Python source files use, found by parsing them."""

from __future__ import annotations

import ast
import re
import warnings
from typing import TYPE_CHECKING, NoReturn, final, override

from .abstract_file_extractor import AbstractFileExtractor
from .extractor_interface import ExtractorInterface

if TYPE_CHECKING:
    from collections.abc import Iterable, Iterator
    from os import PathLike
    from pathlib import Path

    from xtr_translation.message_catalogue import MessageCatalogue

    from .visitor import AbstractVisitor

__all__ = ["PythonAstExtractor"]

# What a file must contain for a visitor to find anything in it: files without it are not parsed.
_CALLS = re.compile(rb"\bt\(|\.trans\(|TranslatableMessage\(")


@final
class PythonAstExtractor(AbstractFileExtractor, ExtractorInterface):
    """Finds messages in ``.py`` files by parsing them and handing their nodes to visitors.

    Nothing is imported or run: the visitors read the syntax tree, so only messages written as
    text are found. A directory is searched through every subdirectory, leaving hidden files
    and directories — those whose name starts with a dot — alone and never walking into a
    symbolic link, so a link pointing back up the tree cannot make it loop; a link to a file is
    read as the file.

    A file the interpreter could not compile — a syntax error, text not in its declared
    encoding, expressions nested too deep — is skipped, its messages unknown: a linter is what
    reports it.

    Example:
        >>> from xtr_translation.extractor.visitor import (
        ...     TranslatableMessageVisitor,
        ...     TransMethodVisitor,
        ... )
        >>> extractor = PythonAstExtractor([TransMethodVisitor(), TranslatableMessageVisitor()])
    """

    __slots__: tuple[str, ...] = ("_prefix", "_visitors")

    def __init__(self, visitors: Iterable[AbstractVisitor], prefix: str = "") -> None:
        """Hand each file parsed to ``visitors``.

        Args:
            visitors: What looks for messages in the parsed files, each in turn on every node.
            prefix: The text put before the id of each message found, as its translation.
        """
        self._visitors = tuple(visitors)
        self._prefix = prefix

    @override
    def extract(
        self,
        resource: str | PathLike[str] | Iterable[str | PathLike[str]],
        catalogue: MessageCatalogue,
    ) -> None:
        """Add to ``catalogue`` the messages used in ``resource``.

        Raises:
            InvalidArgumentError: If ``resource`` names nothing, or names a ``.py`` file that
                does not exist.
            OSError: If a file found cannot be read, or a directory listed.
        """
        for file in self._extract_files(resource):
            tree = _parse(file)
            if tree is None:
                continue
            for visitor in self._visitors:
                visitor.initialize(catalogue, file, self._prefix)
                visitor.before_traverse(tree)
            for node in sorted(ast.walk(tree), key=_position):
                for visitor in self._visitors:
                    visitor.visit_node(node)

    @override
    def set_prefix(self, prefix: str) -> None:
        self._prefix = prefix

    @override
    def _can_be_extracted(self, file: Path) -> bool:
        return file.suffix == ".py" and self._is_file(file)

    @override
    def _extract_from_directory(self, directory: Path) -> Iterator[Path]:
        for parent, subdirectories, names in directory.walk(on_error=_raise):
            subdirectories[:] = sorted(name for name in subdirectories if not name.startswith("."))
            for name in sorted(names):
                file = parent / name
                if not name.startswith(".") and file.suffix == ".py" and file.is_file():
                    yield file


def _parse(file: Path) -> ast.Module | None:
    """Return the syntax tree of ``file``, or nothing when it cannot use a message or compile.

    Parsed from its bytes, so its encoding declaration — or the lack of one, meaning UTF-8 — is
    honoured as the interpreter would.
    """
    source = file.read_bytes()
    if _CALLS.search(source) is None:
        return None
    try:
        # A warning about the code — an invalid escape sequence, say — is the linter's to give.
        with warnings.catch_warnings(action="ignore", category=SyntaxWarning):
            return ast.parse(source, filename=str(file))
    except SyntaxError, RecursionError, MemoryError:
        # MemoryError and RecursionError are how the parser refuses code nested too deep.
        return None


def _position(node: ast.AST) -> tuple[int, int]:
    """Order nodes as they are written; those without a place in the text come first."""
    match node:
        case ast.expr() | ast.stmt():
            return node.lineno, node.col_offset
        case _:
            return 0, 0


def _raise(error: OSError) -> NoReturn:
    """Stop at a directory that cannot be listed, rather than search on as if it held nothing."""
    raise error

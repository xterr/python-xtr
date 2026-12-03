"""What every visitor of a parsed source file shares: where messages go and what text is."""

from __future__ import annotations

import ast
from abc import ABCMeta, abstractmethod
from collections import Counter
from collections.abc import Mapping
from pathlib import Path
from typing import TYPE_CHECKING, cast

from xtr_translation.exception import LogicError

if TYPE_CHECKING:
    from xtr_translation.message_catalogue import MessageCatalogue

__all__ = ["AbstractVisitor"]

_DEFAULT_DOMAIN = "messages"


class AbstractVisitor(metaclass=ABCMeta):
    """Looks at every node of a parsed source file for the messages it uses.

    For each file, an extractor calls :meth:`initialize`, hands the parsed module to
    :meth:`before_traverse`, then each of its nodes, in source order, to :meth:`visit_node`. A
    subclass recognises the calls that name a message; this class works out the text of their
    arguments and records each message.

    Only text known without running the code counts: string literals, ``+`` concatenations of
    text, the value of an assignment expression, and the names of the file's module-level
    constants — a name assigned once, at the top of the module, and bound nowhere else in the
    file. Anything computed at run time — an f-string, a variable, a call — names no message
    the visitor can know, and is passed over.
    """

    __slots__: tuple[str, ...] = ("_catalogue", "_constants", "_file", "_message_prefix")

    def __init__(self) -> None:
        """Start ready for :meth:`initialize`."""
        self._catalogue: MessageCatalogue | None = None
        self._file: Path = Path()
        self._message_prefix: str = ""
        self._constants: dict[str, str] = {}

    def initialize(self, catalogue: MessageCatalogue, file: Path, message_prefix: str) -> None:
        """Record the messages of ``file`` in ``catalogue``, translated as ``message_prefix`` + id.

        Args:
            catalogue: The catalogue the messages go into.
            file: The file visited; each message records where in it it was found.
            message_prefix: The text put before the id of each message, as its translation.
        """
        self._catalogue = catalogue
        self._file = file
        self._message_prefix = message_prefix

    def before_traverse(self, tree: ast.Module) -> None:
        """Learn what the nodes about to be visited need: the module's constant names."""
        self._constants = _module_constants(tree)

    @abstractmethod
    def visit_node(self, node: ast.AST) -> None:
        """Record the messages ``node`` uses, if any."""

    def _add_call_to_catalogue(self, call: ast.Call, message_keywords: tuple[str, ...]) -> None:
        """Record the message ``call`` passes first, in the domain it passes third.

        Either may be passed by keyword instead: the message under one of ``message_keywords``,
        the domain under ``domain``. A domain not known as text leaves the message in the
        default domain; a message not known as text, or empty, is no message.
        """
        message = self._get_string_argument(call, 0, message_keywords)
        if message:
            domain = self._get_string_argument(call, 2, ("domain",))
            self._add_message_to_catalogue(message, domain, call.lineno)

    def _add_message_to_catalogue(self, message: str, domain: str | None, line: int) -> None:
        """Add ``message`` to ``domain``, noting ``line`` of the file in its ``sources``.

        Raises:
            LogicError: If the visitor was not initialized.
        """
        catalogue = self._catalogue
        if catalogue is None:
            raise LogicError("The visitor must be initialized before it visits a node.")
        domain = _DEFAULT_DOMAIN if domain is None else domain
        catalogue.set(message, self._message_prefix + message, domain)
        found = catalogue.get_metadata(message, domain)
        metadata = dict(cast("Mapping[str, object]", found)) if isinstance(found, Mapping) else {}
        sources = metadata.get("sources")
        metadata["sources"] = [
            *(cast("list[str]", sources) if isinstance(sources, list) else []),
            f"{self._file.as_posix()}:{line}",
        ]
        catalogue.set_metadata(message, metadata, domain)

    def _get_string_argument(
        self, call: ast.Call, index: int, keywords: tuple[str, ...]
    ) -> str | None:
        """Return the text ``call`` passes at position ``index``, or under one of ``keywords``.

        An unpacked sequence at or before the position hides what is passed there.
        """
        arguments = call.args
        if any(isinstance(argument, ast.Starred) for argument in arguments[: index + 1]):
            return None
        if index < len(arguments):
            return self._get_string_value(arguments[index])
        for keyword in call.keywords:
            if keyword.arg in keywords:
                return self._get_string_value(keyword.value)
        return None

    def _get_string_value(self, node: ast.expr) -> str | None:
        """Return the text ``node`` is known to hold without running the code, if any."""
        return _string_value(node, self._constants)


def _string_value(node: ast.expr, constants: Mapping[str, str]) -> str | None:
    """Return the text ``node`` holds, ``constants`` naming the text of the module's constants.

    Walked with a stack rather than recursion: a long chain of ``+`` nests as deep as it is
    long.
    """
    parts: list[str] = []
    pending = [node]
    while pending:
        match pending.pop():
            case ast.Constant(value=str() as text):
                parts.append(text)
            case ast.BinOp(left=left, op=ast.Add(), right=right):
                pending.extend((right, left))
            case ast.NamedExpr(value=value):
                pending.append(value)
            case ast.Name(id=name) if name in constants:
                parts.append(constants[name])
            case _:
                return None
    return "".join(parts)


def _module_constants(tree: ast.Module) -> dict[str, str]:
    """Return the text of each module-level constant of ``tree``, by name.

    A constant may be built from those assigned before it, as the module itself would be.
    """
    bindings = _bindings(tree)
    constants: dict[str, str] = {}
    for statement in tree.body:
        match statement:
            case ast.Assign(targets=targets, value=value):
                names = [target.id for target in targets if isinstance(target, ast.Name)]
            case ast.AnnAssign(target=ast.Name(id=name), value=ast.expr() as value):
                names = [name]
            case _:
                continue
        text = _string_value(value, constants)
        if text is not None:
            constants.update((name, text) for name in names if bindings[name] == 1)
    return constants


def _bindings(tree: ast.Module) -> Counter[str]:
    """Count the places of ``tree`` binding each name, wherever they are."""
    bindings: Counter[str] = Counter()
    for node in ast.walk(tree):
        match node:
            case ast.Name(id=name, ctx=ast.Store() | ast.Del()):
                bindings[name] += 1
            case (
                ast.arg(arg=name)
                | ast.FunctionDef(name=name)
                | ast.AsyncFunctionDef(name=name)
                | ast.ClassDef(name=name)
                | ast.ExceptHandler(name=str() as name)
                | ast.MatchAs(name=str() as name)
                | ast.MatchStar(name=str() as name)
                | ast.MatchMapping(rest=str() as name)
            ):
                bindings[name] += 1
            case ast.alias(name=name, asname=asname):
                bindings[asname or name.partition(".")[0]] += 1
            case _:
                pass
    return bindings

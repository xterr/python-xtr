"""The messages made translatable where they are written."""

from __future__ import annotations

import ast
from typing import final, override

from .abstract_visitor import AbstractVisitor

__all__ = ["TranslatableMessageVisitor"]

# How the class may be named once a file's imports are worked out. The bare name stands for a
# class the file uses without importing it.
_CLASS_NAMES = frozenset(
    {
        "TranslatableMessage",
        "xtr_translation.TranslatableMessage",
        "xtr_translation.translatable_message.TranslatableMessage",
    }
)


@final
class TranslatableMessageVisitor(AbstractVisitor):
    """Records the message of every ``TranslatableMessage`` built.

    The message is the first argument, or the one passed as ``message``; the domain the third,
    or the one passed as ``domain``. The file's imports decide which class a name stands for, so
    a ``TranslatableMessage`` imported from another library, or a module of the application, is
    not this library's and is passed over.

    Example:
        After ``from xtr_translation import TranslatableMessage``,
        ``TranslatableMessage("Hello", {}, "greetings")`` records ``Hello`` in the ``greetings``
        domain.
    """

    __slots__: tuple[str, ...] = ("_imports",)

    def __init__(self) -> None:
        """Start knowing no import."""
        super().__init__()
        self._imports: dict[str, str | None] = {}

    @override
    def before_traverse(self, tree: ast.Module) -> None:
        """Learn the module's constants and what each name it imports stands for."""
        super().before_traverse(tree)
        imports: dict[str, str | None] = {}
        for node in ast.walk(tree):
            for name, target in _imported_by(node):
                # A name imported from two places stands for neither.
                imports[name] = target if imports.get(name, target) == target else None
        self._imports = imports

    @override
    def visit_node(self, node: ast.AST) -> None:
        match node:
            case ast.Call(func=func) if self._qualified_name(func) in _CLASS_NAMES:
                self._add_call_to_catalogue(node, ("message",))
            case _:
                pass

    def _qualified_name(self, node: ast.expr) -> str | None:
        """Return the dotted name ``node`` stands for once the file's imports are applied."""
        attributes: list[str] = []
        while isinstance(node, ast.Attribute):
            attributes.append(node.attr)
            node = node.value
        if not isinstance(node, ast.Name):
            return None
        base = self._imports.get(node.id, node.id)
        return None if base is None else ".".join((base, *reversed(attributes)))


def _imported_by(node: ast.AST) -> list[tuple[str, str]]:
    """Return each name ``node`` imports with the dotted name it stands for, if an import."""
    imported: list[tuple[str, str]] = []
    match node:
        case ast.Import(names=aliases):
            for alias in aliases:
                package = alias.name.partition(".")[0]
                imported.append((alias.asname, alias.name) if alias.asname else (package, package))
        case ast.ImportFrom(module=module, names=aliases, level=level):
            package = "." * level + (f"{module}." if module else "")
            imported.extend((alias.asname or alias.name, package + alias.name) for alias in aliases)
        case _:
            pass
    return imported

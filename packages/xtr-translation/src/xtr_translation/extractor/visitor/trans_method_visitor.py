"""The messages a translator, or the ``t`` shortcut, is called with."""

from __future__ import annotations

import ast
from typing import final, override

from .abstract_visitor import AbstractVisitor

__all__ = ["TransMethodVisitor"]


@final
class TransMethodVisitor(AbstractVisitor):
    """Records the message of every call to a function or method named ``trans`` or ``t``.

    The message is the first argument, or the one passed as ``id`` or ``message``; the domain
    the third, or the one passed as ``domain``. What the call is made on is not checked: a
    ``trans`` method of any object counts.

    Example:
        ``translator.trans("Hello", {}, "greetings")`` and ``t("Hello", domain="greetings")``
        both record ``Hello`` in the ``greetings`` domain.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def visit_node(self, node: ast.AST) -> None:
        match node:
            case ast.Call(func=ast.Name(id="trans" | "t") | ast.Attribute(attr="trans" | "t")):
                self._add_call_to_catalogue(node, ("id", "message"))
            case _:
                pass

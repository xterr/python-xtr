"""The text the package writes for a user to read, its errors above all, is plain punctuation.

A message is shown in a terminal, a log or a response body, where an em dash is one more
character outside ASCII to garble; documentation, docstrings and comments are not messages.
"""

from __future__ import annotations

import ast
from pathlib import Path
from typing import TYPE_CHECKING, Final

import xtr_gotenberg

if TYPE_CHECKING:
    from collections.abc import Iterator

_SOURCE: Final = Path(xtr_gotenberg.__file__).parent
_EM_DASH: Final = "\u2014"


def _written_text(module: Path) -> Iterator[tuple[int, str]]:
    """Yield each string the module writes, with its line, leaving its documentation out."""
    tree = ast.parse(module.read_text(encoding="utf-8"))
    documentation = {
        node.value
        for node in ast.walk(tree)
        if isinstance(node, ast.Expr) and isinstance(node.value, ast.Constant)
    }
    for node in ast.walk(tree):
        if (
            isinstance(node, ast.Constant)
            and isinstance(node.value, str)
            and node not in documentation
        ):
            yield node.lineno, node.value


def test_no_text_the_package_writes_holds_an_em_dash() -> None:
    dashed = [
        f"{module.relative_to(_SOURCE)}:{line}"
        for module in sorted(_SOURCE.rglob("*.py"))
        for line, text in _written_text(module)
        if _EM_DASH in text
    ]

    assert dashed == []

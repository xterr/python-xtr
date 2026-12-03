"""Turn flat, dotted message ids into a tree."""

from __future__ import annotations

from typing import TYPE_CHECKING

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["Tree", "expand_to_tree"]

type Tree = dict[str, str | Tree]
"""Messages nested by the segments of their ids; a leaf is a message's text."""


def expand_to_tree(messages: Mapping[str, str]) -> Tree:
    """Nest ``messages`` by the dot-separated segments of their ids.

    Formats that store messages as nested maps write a catalogue's flat ids this way:
    ``{"foo.bar": "value"}`` becomes ``{"foo": {"bar": "value"}}``. A segment cannot be a
    message and a branch at once, so where one id is a prefix of another the deeper id stays
    dotted under the shorter one's parent, whichever came first:

    >>> expand_to_tree({"foo": "a", "foo.bar": "b"})
    {'foo': 'a', 'foo.bar': 'b'}
    >>> expand_to_tree({"foo.bar": "b", "foo": "a"})
    {'foo': 'a', 'foo.bar': 'b'}

    A dot at either end of an id stays with the segment next to it, so ``"foo."`` and
    ``".bar"`` are kept whole.

    Args:
        messages: Message texts keyed by id.

    Returns:
        A new tree; ``messages`` is left as it was.
    """
    tree: Tree = {}
    for message_id, text in messages.items():
        branch, key = _slot(tree, _key_parts(message_id))
        branch[key] = text
    return tree


def _slot(tree: Tree, parts: list[str]) -> tuple[Tree, str]:
    """Return the branch and key where the id made of ``parts`` goes, making branches on the way.

    Walking into a segment that already holds a message stops the walk there: the rest of the id
    stays dotted beside it. Arriving at a segment that already is a branch folds that branch back
    into dotted ids, so the message can take its place.
    """
    branch = tree
    for index, part in enumerate(parts[:-1]):
        child = branch.get(part)
        if isinstance(child, str):
            return branch, ".".join(parts[index:])
        if child is None:
            child = branch[part] = {}
        branch = child
    last = parts[-1]
    child = branch.get(last)
    if isinstance(child, dict) and child:
        _fold(branch, last, child)
    return branch, last


def _fold(branch: Tree, prefix: str, node: Tree) -> None:
    """Write every message under ``node`` into ``branch`` with its id dotted from ``prefix``."""
    for key, value in node.items():
        if isinstance(value, str):
            branch[f"{prefix}.{key}"] = value
        else:
            _fold(branch, f"{prefix}.{key}", value)


def _key_parts(message_id: str) -> list[str]:
    """Split ``message_id`` on dots, keeping a leading or a trailing dot with its segment.

    An id made only of dots, or empty, has no segment to keep them with and stays whole.
    """
    parts = message_id.split(".")
    if not any(parts):
        return [message_id]
    last = len(parts) - 1
    result: list[str] = []
    buffer = ""
    for index, part in enumerate(parts):
        if index == 0 and not part:
            buffer = "."
        elif index == last and not part:
            result.append(buffer + ".")
        elif index < last and not parts[index + 1]:
            buffer += part
        elif buffer:
            result.append(buffer + part)
            buffer = ""
        else:
            result.append(part)
    return result

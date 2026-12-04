"""Translations stored as a YAML mapping."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_translation.exception import InvalidResourceError, LogicError

from .file_loader import FileLoader

if TYPE_CHECKING:
    from collections.abc import Callable
    from pathlib import Path

    from yaml import Node

__all__ = ["YamlFileLoader"]

_NO_YAML: Final = (
    "Loading translations from YAML needs the PyYAML package: install this package with its "
    'yaml extra, `uv add "xtr-translation[yaml]"`.'
)

# How many nodes the aliases of a file may bring in beyond themselves. An alias repeats the
# whole node it stands for, and every repeat is read again as messages: sharing a text or
# merging a mapping stays far below this, while a few lines whose aliases each repeat the line
# before ten times would expand to billions of messages.
_ALIAS_LIMIT: Final = 100_000

# Sizes are only compared with the limit, so any size past this one means the same; capping
# them keeps the sums small however far the aliases of a file would expand it.
_SIZE_CAP: Final = 2**62


@final
class YamlFileLoader(FileLoader):
    """Loads a YAML mapping, nested mappings giving dotted message ids.

    Only plain data is read: a tag naming a Python object is refused, never built. A file holding
    nothing, or only ``null``, holds no messages; any other document must be a mapping. An alias
    may repeat a text or merge a mapping, but not stand inside the node it names, and the aliases
    of a file may bring in a hundred thousand nodes at most.

    A value is read the way YAML 1.1 reads it, so a text or an id it would read as something
    else — ``yes``, ``off``, ``12:30``, ``010`` — must be quoted to stay text.

    Reading YAML needs PyYAML, which the ``yaml`` extra installs.
    """

    __slots__: tuple[str, ...] = ()

    @override
    def _load_resource(self, path: Path) -> object:
        try:
            import yaml  # noqa: PLC0415 — optional: the yaml extra installs it
        except ImportError as error:
            raise LogicError(_NO_YAML) from error
        text = self._read_text(path)
        try:
            return _parse(text, path)
        except yaml.YAMLError as error:
            msg = f'The file "{path}" does not contain valid YAML: {error}'
            raise InvalidResourceError(msg) from error
        except RecursionError as error:
            # The parser takes a frame for every level a node is nested in.
            msg = f'The file "{path}" nests its YAML too deep to read.'
            raise InvalidResourceError(msg) from error


def _parse(text: str, path: Path) -> object:
    """Return the one document ``text`` holds, or ``None`` when it holds none.

    The document is composed into nodes first, where an alias is the very node it names, and
    built only once its aliases are known not to expand it past the limit.

    Raises:
        yaml.YAMLError: If ``text`` is not one YAML document of plain data.
        InvalidResourceError: If the aliases of the document stand inside what they name, or
            bring in too many nodes.
    """
    from yaml import SafeLoader  # noqa: PLC0415 — optional: the caller imported it already

    loader = SafeLoader(text)
    try:
        root = loader.get_single_node()
        if root is None:
            return None
        _check_aliases(root, path)
        # The stubs leave the node it takes untyped.
        construct = cast("Callable[[Node], object]", loader.construct_document)
        return construct(root)
    finally:
        loader.dispose()


def _check_aliases(root: Node, path: Path) -> None:
    """Refuse a document whose aliases stand inside what they name, or bring in too much.

    Each node is visited once, however many aliases stand for it, so the check costs what the
    file is long, not what its aliases would expand it to.

    Raises:
        InvalidResourceError: If an alias stands inside the node it names, or the aliases bring
            in more than ``_ALIAS_LIMIT`` nodes beyond themselves.
    """
    from yaml import MappingNode, SequenceNode  # noqa: PLC0415 — optional: the caller imported it

    def children(node: Node) -> list[Node]:
        if isinstance(node, MappingNode):
            return [child for pair in cast("list[tuple[Node, Node]]", node.value) for child in pair]
        if isinstance(node, SequenceNode):
            return cast("list[Node]", node.value)
        return []

    # The size of each node once every alias under it is written out in full.
    sizes: dict[Node, int] = {}
    # The nodes whose children are still being sized: meeting one again means a loop.
    open_nodes: set[Node] = set()
    references = 0
    pending: list[tuple[Node, bool]] = [(root, False)]
    while pending:
        node, sized_below = pending.pop()
        if sized_below:
            open_nodes.remove(node)
            sizes[node] = min(1 + sum(sizes[child] for child in children(node)), _SIZE_CAP)
        elif node in open_nodes:
            msg = f'The file "{path}" has an alias inside the node it stands for.'
            raise InvalidResourceError(msg)
        elif node not in sizes:
            open_nodes.add(node)
            nested = children(node)
            references += len(nested)
            pending.append((node, True))
            pending.extend((child, False) for child in nested)
    # Written out without aliases, a document holds one node more than it has references; an
    # alias standing for a mapping or a list adds every node of it beyond the alias itself.
    if sizes[root] - references - 1 > _ALIAS_LIMIT:
        msg = f'The aliases of the file "{path}" bring in more than {_ALIAS_LIMIT} nodes.'
        raise InvalidResourceError(msg)

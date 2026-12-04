"""Translations written as a YAML mapping."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Final, cast, final, override

from xtr_translation.exception import InvalidArgumentError, LogicError
from xtr_translation.util.array_converter import expand_to_tree

from .file_dumper import FileDumper

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from yaml import Node

    from xtr_translation.message_catalogue_interface import MessageCatalogueInterface

__all__ = ["YamlFileDumper"]

_NO_YAML: Final = (
    "Writing translations as YAML needs the PyYAML package: install this package with its "
    'yaml extra, `uv add "xtr-translation[yaml]"`.'
)

# What YAML reads as a line break. Written as it is, one starts a new line of the file, and
# some fold into a space when read back; escaped inside double quotes, every one stays as it was.
_LINE_BREAKS: Final = frozenset("\n\r\x85\u2028\u2029")


@final
class YamlFileDumper(FileDumper):
    """Writes a domain as a YAML mapping of message texts keyed by id.

    Text beyond ASCII is written as it is, a text is never wrapped however long, and a line
    break in one is escaped inside double quotes. A text YAML would read as something else —
    ``yes``, ``12``, ``~`` — is quoted, so the file loads back as it was written. Nested levels
    are indented by four spaces.

    Writing YAML needs PyYAML, which the ``yaml`` extra installs.

    Options:
        path: The directory the files are written under (required).
        as_tree: Whether to nest the messages by the dot-separated segments of their ids,
            ``False`` by default: ``form.submit`` is then written as ``submit`` under ``form``.
        inline: How many levels of nesting are written as indented blocks, ``2`` by default;
            deeper ones are written inline, on the line of their key.
    """

    __slots__: tuple[str, ...] = ("_extension",)

    def __init__(self, extension: str = "yml") -> None:
        """Write files with ``extension``.

        Args:
            extension: The extension of the files written, without its dot: ``yml`` by default,
                ``yaml`` for the other spelling of the format.
        """
        super().__init__()
        self._extension: str = extension

    @override
    def format_catalogue(
        self,
        messages: MessageCatalogueInterface,
        domain: str,
        options: Mapping[str, object] | None = None,
    ) -> str:
        settings = options or {}
        as_tree = settings.get("as_tree", False)
        if not isinstance(as_tree, bool):
            msg = f"The as_tree option must be a bool, got {as_tree!r}."
            raise InvalidArgumentError(msg)
        inline = settings.get("inline", 2)
        if not isinstance(inline, int) or isinstance(inline, bool) or inline < 1:
            msg = f"The inline option must be a number of levels from 1 up, got {inline!r}."
            raise InvalidArgumentError(msg)
        flat = messages.all(domain)
        return _to_yaml(expand_to_tree(flat) if as_tree else flat, inline)

    @override
    def _get_extension(self) -> str:
        return self._extension


def _to_yaml(data: Mapping[str, object], inline: int) -> str:
    """Return ``data`` as YAML, every mapping ``inline`` levels deep or deeper written inline."""
    try:
        import yaml  # noqa: PLC0415 — optional: the yaml extra installs it
        from yaml.representer import SafeRepresenter  # noqa: PLC0415 — optional, as above
    except ImportError as error:
        raise LogicError(_NO_YAML) from error
    # The stubs leave untyped what a representer takes and what serialize writes.
    represent = cast("Callable[[object], Node]", SafeRepresenter(sort_keys=False).represent_data)
    serialize = cast("Callable[..., str]", yaml.serialize)
    root = represent(data)
    pending: list[tuple[Node, int]] = [(root, 0)]
    while pending:
        node, depth = pending.pop()
        if isinstance(node, yaml.MappingNode):
            node.flow_style = depth >= inline
            pairs = cast("list[tuple[Node, Node]]", node.value)
            pending.extend((child, depth + 1) for pair in pairs for child in pair)
        elif isinstance(node, yaml.ScalarNode):
            text = cast("str", node.value)
            if not _LINE_BREAKS.isdisjoint(text):
                node.style = '"'
    return serialize(root, Dumper=yaml.SafeDumper, indent=4, width=math.inf, allow_unicode=True)

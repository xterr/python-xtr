"""What a default-options configuration holds against what its builder lets be configured.

Both sides are read the same way — each option's name, mapped to the types it may hold — so a
test compares them whole: an option the builder gained and the configuration lacks, one the
configuration keeps after the builder dropped it, or one whose type drifted, all show up as a
difference between the two mappings.
"""

from __future__ import annotations

import dataclasses
from types import GenericAlias, NoneType, UnionType
from typing import TYPE_CHECKING, cast, get_args, get_type_hints

if TYPE_CHECKING:
    from _typeshed import DataclassInstance

    from xtr_gotenberg.builder import AbstractBuilder

__all__ = ["node_types", "option_types"]


def node_types(
    builder_class: type[AbstractBuilder[object, object]],
) -> dict[str, frozenset[object]]:
    """Return the types a default of each configuration node of ``builder_class`` may hold.

    A node takes the type of its setter's value; one taking any number of values takes a
    tuple of them. Either may be left unset, as ``None``.
    """
    return {
        name: _members(
            GenericAlias(tuple, (node.value_type, ...)) if node.variadic else node.value_type
        )
        | {NoneType}
        for name, node in builder_class.configuration_nodes().items()
    }


def option_types(config_class: type[DataclassInstance]) -> dict[str, frozenset[object]]:
    """Return the types each field of ``config_class`` may hold, as it annotates them."""
    hints = cast("dict[str, object]", get_type_hints(config_class))

    return {field.name: _members(hints[field.name]) for field in dataclasses.fields(config_class)}


def _members(annotation: object) -> frozenset[object]:
    """Return the types a union joins, or the one type that is not a union."""
    if isinstance(annotation, UnionType):
        return frozenset(get_args(annotation))
    return frozenset({annotation})

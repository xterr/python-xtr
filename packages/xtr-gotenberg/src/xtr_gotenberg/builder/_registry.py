"""What a builder class declares with the builder decorators, read once per class.

Reading a class is the costly part — its whole hierarchy is walked and the setters'
annotations are evaluated — so it is done the first time one of its builders needs it and
kept: every later builder of the class starts from what was read.
"""

from __future__ import annotations

import inspect
from collections.abc import Callable, Iterable, Mapping
from dataclasses import dataclass
from functools import cache
from typing import Final, cast, final, get_type_hints

from xtr_gotenberg.decorator._marker import (
    HEADER_NAMES_ATTRIBUTE,
    PAYLOAD_FIELDS_ATTRIBUTE,
    is_configuration_node,
    names_on,
)
from xtr_gotenberg.exception import LogicError

from .configuration_node import ConfigurationNode

__all__ = ["BuilderRegistry", "Normalizer", "registry_of"]

type Normalizer = Callable[..., Iterable[tuple[str, object]]]
"""A method writing form fields or headers: called with the builder, the name it normalizes
and the value held under it, it produces each name to send with its value."""

_Parameter: Final = inspect.Parameter

# How a setter may take the value of its option: by position, once or any number of times.
_VALUE_KINDS: Final = (
    _Parameter.POSITIONAL_ONLY,
    _Parameter.POSITIONAL_OR_KEYWORD,
    _Parameter.VAR_POSITIONAL,
)
_VARIADIC_KINDS: Final = (_Parameter.VAR_POSITIONAL, _Parameter.VAR_KEYWORD)


@final
@dataclass(frozen=True, slots=True)
class BuilderRegistry:
    """What one builder class declares, its parents and mixins included.

    Attributes:
        configuration_nodes: The options an application may configure, by name.
        payload_normalizers: The method writing each form field that has one, by field.
        header_normalizers: The method writing each header that has one, by header.
    """

    configuration_nodes: Mapping[str, ConfigurationNode]
    payload_normalizers: Mapping[str, Normalizer]
    header_normalizers: Mapping[str, Normalizer]


@cache
def registry_of(builder_class: type) -> BuilderRegistry:
    """Return what ``builder_class`` declares, reading it the first time only.

    A method redefined in a subclass is read from the subclass: decorated again it replaces
    the inherited declaration, left undecorated it declares nothing any more. Of two
    normalizers naming the same field, the one of the more derived class writes it.

    Raises:
        LogicError: When a setter declared a configuration node does not take its value as
            its first parameter and nothing else, or names no type for it, or one that cannot
            be read at run time.
    """
    declared = _declared_on(builder_class)

    return BuilderRegistry(
        {
            name: _node(builder_class, name, member)
            for name, member in declared.items()
            if is_configuration_node(member)
        },
        _normalizers(declared, PAYLOAD_FIELDS_ATTRIBUTE),
        _normalizers(declared, HEADER_NAMES_ATTRIBUTE),
    )


def _declared_on(builder_class: type) -> dict[str, object]:
    """Return every attribute of the class, each as the most derived class defining it does.

    They come in the order they are defined, base classes first, so of two declarations the
    later one is from the more derived class.
    """
    declared: dict[str, object] = {}
    for klass in reversed(builder_class.__mro__):
        # A class namespace holds anything; each value is only probed for markers.
        for name, member in cast("Mapping[str, object]", vars(klass)).items():
            # Taken out first, so a redefinition counts as declared where it is redefined.
            _ = declared.pop(name, None)
            declared[name] = member

    return declared


def _normalizers(declared: Mapping[str, object], attribute: str) -> dict[str, Normalizer]:
    """Return the normalizer of each name recorded under ``attribute``."""
    return {
        # Only what can be called was ever marked: the decorators refuse anything else.
        name: cast("Normalizer", member)
        for member in declared.values()
        for name in names_on(member, attribute)
    }


def _node(builder_class: type, name: str, setter: object) -> ConfigurationNode:
    """Describe the option the setter ``name`` of ``builder_class`` declares.

    Raises:
        LogicError: When the setter cannot be given one configured value, or the type of
            that value is not annotated or cannot be evaluated.
    """
    # The decorator takes nothing but a callable.
    function = cast("Callable[..., object]", setter)
    described = f"{builder_class.__qualname__}.{name}"
    # After the builder itself: the value, then only what the setter can do without.
    parameters = list(inspect.signature(function).parameters.values())[1:]
    if (
        not parameters
        or parameters[0].kind not in _VALUE_KINDS
        or any(_is_required(parameter) for parameter in parameters[1:])
    ):
        raise LogicError(
            f"{described} is declared a configuration node, so it has to take the option's "
            "value as its first parameter, by position, and need no other."
        )
    value = parameters[0]
    try:
        hints = get_type_hints(function)
    except NameError as error:
        raise LogicError(
            f"{described} is declared a configuration node, so the type of its value is read "
            f"at run time, and {error}: import what its annotations name outside "
            "TYPE_CHECKING."
        ) from error
    if value.name not in hints:
        raise LogicError(
            f"{described} is declared a configuration node, so the type of its value is read "
            f"at run time, and its first parameter has none: annotate {value.name!r}."
        )
    value_type = cast("object", hints[value.name])

    return ConfigurationNode(
        name, function, value_type, variadic=value.kind is _Parameter.VAR_POSITIONAL
    )


def _is_required(parameter: inspect.Parameter) -> bool:
    """Tell whether a call has to give ``parameter``."""
    has_default = cast("object", parameter.default) is not _Parameter.empty

    return not has_default and parameter.kind not in _VARIADIC_KINDS

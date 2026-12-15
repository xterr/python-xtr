"""An option of a builder an application may configure a default for."""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import final

__all__ = ["ConfigurationNode"]


@final
@dataclass(frozen=True, slots=True)
class ConfigurationNode:
    """An option of a builder an application may configure a default for.

    One per setter declared with
    :func:`~xtr_gotenberg.decorator.configuration_node`: what the configuration needs to
    know to hold a default of the right type, and to give it to a new builder.

    Attributes:
        name: The option's name, which is the setter's.
        setter: The setter as its class declares it, so it is called with the builder first.
        value_type: The type of the value the setter takes: the annotation of its first
            parameter, evaluated.
        variadic: Whether the setter takes any number of values (``*paths``). The option
            then holds a sequence of ``value_type``, each item given as an argument.
    """

    name: str
    setter: Callable[..., object]
    value_type: object
    variadic: bool = False

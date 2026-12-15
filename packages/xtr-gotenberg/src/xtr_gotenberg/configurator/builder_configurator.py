"""Gives a new builder the default options the application configured for its class."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from collections.abc import Iterator, Mapping, Sequence

    from xtr_gotenberg.builder import AbstractBuilder, ConfigurationNode

__all__ = ["BuilderConfigurator"]

type _Call = tuple[ConfigurationNode, tuple[object, ...]]
"""A setter to call on a new builder, with the arguments it is called with."""


@final
class BuilderConfigurator:
    """Gives each new builder the defaults the application configured for its class.

    A default is configured for an option of a builder class: the name of a setter the class
    declares with :func:`~xtr_gotenberg.decorator.configuration_node`, mapped to the value it
    is called with. A new builder goes through :meth:`configure` before it is handed out, so
    its defaults are set first and anything set on it afterwards replaces them.

    ``None`` leaves an option unset, so a configuration may name every option and give only
    some. A setter taking any number of values takes each item of a tuple or a list as an
    argument of its own, and any other value as its one argument.
    """

    __slots__ = ("_calls",)

    def __init__(
        self,
        default_options: Mapping[type[AbstractBuilder[object, object]], Mapping[str, object]],
    ) -> None:
        """Read the defaults of each builder class; no builder is made, nothing is called.

        Args:
            default_options: For each builder class, its options' defaults by option name,
                set in this order.

        Raises:
            InvalidBuilderConfigurationError: When an option named is not one its class
                declares configurable.
        """
        self._calls: dict[type[AbstractBuilder[object, object]], tuple[_Call, ...]] = {
            builder_class: tuple(_calls(builder_class, defaults))
            for builder_class, defaults in default_options.items()
        }

    def configure[BuilderT: AbstractBuilder[object, object]](self, builder: BuilderT) -> BuilderT:
        """Set on ``builder`` the defaults configured for its class.

        Args:
            builder: A new builder, nothing set on it yet.

        Returns:
            ``builder``, its defaults set.

        Raises:
            InvalidBuilderConfigurationError: When the builder refuses a default.
        """
        for node, arguments in self._calls.get(type(builder), ()):
            _ = node.setter(builder, *arguments)

        return builder


def _calls(
    builder_class: type[AbstractBuilder[object, object]], defaults: Mapping[str, object]
) -> Iterator[_Call]:
    """Produce the setter call giving each default of ``builder_class`` that is set.

    Raises:
        InvalidBuilderConfigurationError: When an option named is not configurable.
    """
    nodes = builder_class.configuration_nodes()
    for name, value in defaults.items():
        node = nodes.get(name)
        if node is None:
            raise InvalidBuilderConfigurationError(
                f"{builder_class.__name__} has no option {name!r} to configure a default for: "
                f"configure one of {', '.join(sorted(nodes))}"
            )
        if value is not None:
            yield node, _arguments(node, value)


def _arguments(node: ConfigurationNode, value: object) -> tuple[object, ...]:
    """Return the arguments the setter of ``node`` gives ``value`` with."""
    match value:
        case tuple() | list() if node.variadic:
            # Narrowed to a sequence of what nobody typed; each item is one argument.
            return tuple(cast("Sequence[object]", value))
        case _:
            return (value,)

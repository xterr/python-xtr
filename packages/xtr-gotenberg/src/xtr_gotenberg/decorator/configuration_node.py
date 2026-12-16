"""Declaring a builder's setter an option an application may configure a default for."""

from __future__ import annotations

from typing import TYPE_CHECKING

from ._marker import CONFIGURATION_NODE_ATTRIBUTE

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ["configuration_node"]


def configuration_node[**P, R](setter: Callable[P, R]) -> Callable[P, R]:
    """Declare a setter an option the application's configuration may give a default for.

    The option is named after the setter and takes the type of the setter's first parameter,
    so the two cannot drift apart::

        class PageBehavior(BuilderInterface, ABC):
            @configuration_node
            def landscape(self, landscape: bool = True) -> Self:
                self.get_body_bag().set("landscape", landscape)
                return self

    A default the application configured for ``landscape`` is then given to this setter when
    the builder is made, before any call of its own. A setter taking any number of values
    (``*paths``) is given each value of the configured sequence.

    The setter takes its value as its first parameter and needs no other. That type is read
    when the builder class is first used, so a type the setter names is imported for real,
    not under ``TYPE_CHECKING``.

    Args:
        setter: The method to declare. It is handed back as it is, its signature unchanged.

    Returns:
        ``setter`` itself.
    """
    setattr(setter, CONFIGURATION_NODE_ATTRIBUTE, True)
    return setter

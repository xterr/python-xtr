"""What the environment reads from every extension it is built with."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    import jinja2.ext

__all__ = ["ExtensionInterface"]


@runtime_checkable
class ExtensionInterface(Protocol):
    """Adds filters, functions, tests, variables and tags to the template environment.

    Every extension is read once, when the environment is built. Two extensions offering the
    same name of the same kind is a configuration mistake, not an override.
    """

    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        """Return the filters to add, by the name templates apply them with (``value|name``).

        A filter may be ``async``: the environment awaits what it returns. A synchronous
        filter asking for nothing is called while the template compiles when its arguments
        are constants, its result kept in the compiled template; one reading state that
        changes per request is ``async`` or asks for the context (``jinja2.pass_context``).
        """
        ...

    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        """Return the functions to add, by the name templates call them with (``name(...)``).

        A function may be ``async``: the environment awaits what it returns.
        """
        ...

    def get_tests(self) -> Mapping[str, Callable[..., object]]:
        """Return the tests to add, by the name templates check them with (``value is name``).

        A test returns a truth value, or an awaitable of one. Like a filter, a synchronous
        test reading state that changes per request is ``async`` or asks for the context.
        """
        ...

    def get_globals(self) -> Mapping[str, object]:
        """Return the variables every template sees, by name."""
        ...

    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        """Return the engine extensions that add tags to the template syntax.

        The environment builds them itself, so they cannot be handed a service: they reach
        one through :meth:`get_environment_attributes`.
        """
        ...

    def get_environment_attributes(self) -> Mapping[str, object]:
        """Return attributes to set on the environment, by name.

        A tag extension reads them as ``self.environment.<name>`` — the way the services it
        needs reach it.
        """
        ...

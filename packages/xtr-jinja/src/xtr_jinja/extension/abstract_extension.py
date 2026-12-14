"""The base an extension overrides only what it adds on."""

from __future__ import annotations

from typing import TYPE_CHECKING, override

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping, Sequence

    import jinja2.ext

__all__ = ["AbstractExtension"]


class AbstractExtension:
    """An extension adding nothing until a subclass overrides one of its getters.

    A subclass is an :class:`~xtr_jinja.extension.ExtensionInterface` and overrides only what
    it adds — its filters, say — leaving the rest empty::

        class Formatting(AbstractExtension):
            @override
            def get_filters(self) -> Mapping[str, Callable[..., object]]:
                return {"shout": str.upper}
    """

    __slots__: tuple[str, ...] = ()

    @override
    def __repr__(self) -> str:
        """Return the extension's class name, which an error about what it adds names."""
        return type(self).__qualname__

    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        """Return no filter."""
        return {}

    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        """Return no function."""
        return {}

    def get_tests(self) -> Mapping[str, Callable[..., object]]:
        """Return no test."""
        return {}

    def get_globals(self) -> Mapping[str, object]:
        """Return no variable."""
        return {}

    def get_tags(self) -> Sequence[type[jinja2.ext.Extension]]:
        """Return no tag extension."""
        return ()

    def get_environment_attributes(self) -> Mapping[str, object]:
        """Return no environment attribute."""
        return {}

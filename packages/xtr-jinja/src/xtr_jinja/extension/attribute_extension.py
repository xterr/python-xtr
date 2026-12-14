"""The extension a service's decorated methods make."""

from __future__ import annotations

import functools
import inspect
from typing import TYPE_CHECKING, assert_never, cast, final, override

import jinja2
from markupsafe import Markup

from xtr_jinja.decorator import jinja_callable_methods_of
from xtr_jinja.exception import LogicError

from .abstract_extension import AbstractExtension

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable, Mapping

    from xtr_jinja.decorator import JinjaCallableKind, JinjaCallableMarker

__all__ = ["AttributeExtension"]


@final
class AttributeExtension(AbstractExtension):
    """The filters, functions and tests a service declares with the decorators.

    Each is the service's method, bound to it — the instance given here, built by the
    container or by hand::

        extension = AttributeExtension(Formatting())
        environment.filters.update(extension.get_filters())

    A method asking for the context or the environment receives it first; a method declared
    safe returns :class:`~markupsafe.Markup`, after its result is awaited when it is
    ``async``. The service's properties are never read.

    Raises:
        LogicError: If two methods declare the same name for the same kind — a filter and a
            test may share one.
    """

    __slots__: tuple[str, ...] = ("_filters", "_functions", "_owner", "_tests")

    def __init__(self, service: object) -> None:
        """Collect the callables ``service`` declares, bound to it."""
        self._filters: dict[str, Callable[..., object]] = {}
        self._functions: dict[str, Callable[..., object]] = {}
        self._tests: dict[str, Callable[..., object]] = {}
        declared_by: dict[tuple[JinjaCallableKind, str], str] = {}
        owner = type(service).__qualname__
        self._owner = owner
        for method, markers in jinja_callable_methods_of(type(service)).items():
            for marker in markers:
                name = method if marker.name is None else marker.name
                where = f"{owner}.{method}()"
                if (marker.kind, name) in declared_by:
                    first = declared_by[marker.kind, name]
                    raise LogicError(
                        f"{first} and {where} both declare the jinja {marker.kind} {name!r}."
                    )
                declared_by[marker.kind, name] = where
                # A marker is only found on a function, so what the service holds under its
                # name is that function bound to the service.
                bound = cast("Callable[..., object]", getattr(service, method))
                self._callables_of(marker.kind)[name] = _template_callable(bound, marker)

    @override
    def __repr__(self) -> str:
        """Return the class of the service the extension was built from, which errors name."""
        return f"AttributeExtension({self._owner})"

    @override
    def get_filters(self) -> Mapping[str, Callable[..., object]]:
        return self._filters

    @override
    def get_functions(self) -> Mapping[str, Callable[..., object]]:
        return self._functions

    @override
    def get_tests(self) -> Mapping[str, Callable[..., object]]:
        return self._tests

    def _callables_of(self, kind: JinjaCallableKind) -> dict[str, Callable[..., object]]:
        match kind:
            case "filter":
                return self._filters
            case "function":
                return self._functions
            case "test":
                return self._tests
            case _:  # pragma: no cover -- exhaustive over JinjaCallableKind
                # A kind added to JinjaCallableKind without a case fails the type check here.
                assert_never(kind)


def _template_callable(
    method: Callable[..., object], marker: JinjaCallableMarker
) -> Callable[..., object]:
    """Return what the environment calls for ``method``, as ``marker`` declares it.

    The engine reads what to pass first from an attribute of the callable, and a bound
    method takes no attribute, so a method needing one is wrapped in a function of its own.
    """
    if not (marker.is_safe or marker.needs_context or marker.needs_environment):
        return method
    call = _forwarding(method, is_safe=marker.is_safe)
    if marker.needs_context:
        return jinja2.pass_context(call)
    if marker.needs_environment:
        return jinja2.pass_environment(call)
    return call


def _forwarding(method: Callable[..., object], *, is_safe: bool) -> Callable[..., object]:
    """Return a function calling ``method``, its result marked safe when ``is_safe``.

    The function keeps the method's name, docstring and signature, and is ``async`` when the
    method is.
    """
    if inspect.iscoroutinefunction(method):
        awaited = cast("Callable[..., Awaitable[object]]", method)

        @functools.wraps(method)
        async def call_async(*args: object, **kwargs: object) -> object:
            result = await awaited(*args, **kwargs)
            return Markup(result) if is_safe else result  # noqa: S704 — declared safe by its author

        return call_async

    @functools.wraps(method)
    def call(*args: object, **kwargs: object) -> object:
        result = method(*args, **kwargs)
        return Markup(result) if is_safe else result  # noqa: S704 — declared safe by its author

    return call

"""Declaring a method of a service a template filter."""

from __future__ import annotations

from typing import TYPE_CHECKING, overload

from .jinja_callable_marker import JinjaCallableMarker

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ["as_jinja_filter"]


@overload
def as_jinja_filter[F: Callable[..., object]](method: F, /) -> F: ...


@overload
def as_jinja_filter[F: Callable[..., object]](
    *,
    name: str | None = ...,
    needs_context: bool = ...,
    needs_environment: bool = ...,
    is_safe: bool = ...,
) -> Callable[[F], F]: ...


def as_jinja_filter[F: Callable[..., object]](
    method: F | None = None,
    /,
    *,
    name: str | None = None,
    needs_context: bool = False,
    needs_environment: bool = False,
    is_safe: bool = False,
) -> F | Callable[[F], F]:
    """Declare a method of a service a filter, applied in templates as ``value|name``.

    The value before the pipe is the first argument after ``self``; the filter's own
    arguments follow. The method is called on the service the container builds, so it may
    use whatever the service was given, and may be ``async``::

        class Formatting:
            @as_jinja_filter
            def shout(self, value: str) -> str:
                return value.upper()

            @as_jinja_filter(name="price", is_safe=True)
            async def format_price(self, amount: Decimal) -> str:
                return f"<data>{escape(await self._rates.convert(amount))}</data>"

    Without the container, :class:`~xtr_jinja.extension.AttributeExtension` builds the same
    filters from an instance.

    A synchronous filter asking for nothing is called while the template compiles when its
    arguments are constants — ``{{ 'Hello'|name }}`` — and its result kept in the compiled
    template. One reading state that changes per request, such as the locale or the user, is
    ``async`` or takes ``needs_context=True``, even if it leaves the context unread.

    Args:
        method: The method, when the decorator is applied without parentheses.
        name: The filter's name; the method's name when left out.
        needs_context: Pass the render context before the value; this also keeps the filter
            from being called while the template compiles.
        needs_environment: Pass the environment before the value.
        is_safe: The result is markup: autoescaping leaves it as is.

    Raises:
        LogicError: When both the context and the environment are asked for, or the
            decorated function is not a method of a class.
    """
    marker = JinjaCallableMarker(
        kind="filter",
        name=name,
        needs_context=needs_context,
        needs_environment=needs_environment,
        is_safe=is_safe,
    )
    return marker.attach_to if method is None else marker.attach_to(method)

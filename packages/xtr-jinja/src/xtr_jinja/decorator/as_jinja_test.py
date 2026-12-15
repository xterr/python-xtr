"""Declaring a method of a service a template test."""

from __future__ import annotations

from typing import TYPE_CHECKING, overload

from .jinja_callable_marker import JinjaCallableMarker

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ["as_jinja_test"]


@overload
def as_jinja_test[F: Callable[..., object]](method: F, /) -> F: ...


@overload
def as_jinja_test[F: Callable[..., object]](
    *,
    name: str | None = ...,
    needs_context: bool = ...,
    needs_environment: bool = ...,
) -> Callable[[F], F]: ...


def as_jinja_test[F: Callable[..., object]](
    method: F | None = None,
    /,
    *,
    name: str | None = None,
    needs_context: bool = False,
    needs_environment: bool = False,
) -> F | Callable[[F], F]:
    """Declare a method of a service a test, checked in templates as ``value is name``.

    The value before ``is`` is the first argument after ``self``; ``value is name(x)``
    passes ``x`` after it. The method returns a truth value — there is no ``is_safe``, since
    markup is a string and would always be true. It is called on the service the container
    builds, and may be ``async``::

        class Catalogue:
            @as_jinja_test
            async def in_stock(self, product: Product) -> bool:
                return await self._stock.available(product.sku) > 0

    Without the container, :class:`~xtr_jinja.extension.AttributeExtension` builds the same
    tests from an instance.

    A synchronous test asking for nothing is checked while the template compiles when its
    arguments are constants, and its answer kept in the compiled template. One reading state
    that changes per request, such as the user, is ``async`` or takes ``needs_context=True``,
    even if it leaves the context unread.

    Args:
        method: The method, when the decorator is applied without parentheses.
        name: The test's name; the method's name when left out.
        needs_context: Pass the render context before the value; this also keeps the test
            from being checked while the template compiles.
        needs_environment: Pass the environment before the value.

    Raises:
        LogicError: When both the context and the environment are asked for, or the
            decorated function is not a method of a class.
    """
    marker = JinjaCallableMarker(
        kind="test",
        name=name,
        needs_context=needs_context,
        needs_environment=needs_environment,
    )
    return marker.attach_to if method is None else marker.attach_to(method)

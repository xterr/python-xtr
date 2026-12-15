"""Declaring a method of a service a template function."""

from __future__ import annotations

from typing import TYPE_CHECKING, overload

from .jinja_callable_marker import JinjaCallableMarker

if TYPE_CHECKING:
    from collections.abc import Callable

__all__ = ["as_jinja_function"]


@overload
def as_jinja_function[F: Callable[..., object]](method: F, /) -> F: ...


@overload
def as_jinja_function[F: Callable[..., object]](
    *,
    name: str | None = ...,
    needs_context: bool = ...,
    needs_environment: bool = ...,
    is_safe: bool = ...,
) -> Callable[[F], F]: ...


def as_jinja_function[F: Callable[..., object]](
    method: F | None = None,
    /,
    *,
    name: str | None = None,
    needs_context: bool = False,
    needs_environment: bool = False,
    is_safe: bool = False,
) -> F | Callable[[F], F]:
    """Declare a method of a service a function, called in templates as ``name(...)``.

    The call's arguments are the method's after ``self``. The method is called on the
    service the container builds, so it may use whatever the service was given, and may be
    ``async``::

        class Navigation:
            @as_jinja_function
            async def menu_items(self, section: str) -> list[MenuItem]:
                return await self._menus.items_of(section)

            @as_jinja_function(needs_context=True)
            def page_title(self, context: Context) -> str:
                return f"{context.get('title', 'Home')} - Shop"

    Without the container, :class:`~xtr_jinja.extension.AttributeExtension` builds the same
    functions from an instance.

    Args:
        method: The method, when the decorator is applied without parentheses.
        name: The function's name; the method's name when left out.
        needs_context: Pass the render context before the call's arguments.
        needs_environment: Pass the environment before the call's arguments.
        is_safe: The result is markup: autoescaping leaves it as is.

    Raises:
        LogicError: When both the context and the environment are asked for, or the
            decorated function is not a method of a class.
    """
    marker = JinjaCallableMarker(
        kind="function",
        name=name,
        needs_context=needs_context,
        needs_environment=needs_environment,
        is_safe=is_safe,
    )
    return marker.attach_to if method is None else marker.attach_to(method)

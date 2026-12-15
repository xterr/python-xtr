"""Reading the template-callable declarations back off a class."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast

from .jinja_callable_marker import JinjaCallableMarker

if TYPE_CHECKING:
    from collections.abc import Mapping

__all__ = ["jinja_callable_methods_of", "jinja_callables_declared_on"]


def jinja_callable_methods_of(cls: type) -> dict[str, tuple[JinjaCallableMarker, ...]]:
    """Return the markers of every declared method of ``cls``, inherited ones included.

    Keys are the methods' attribute names, sorted. A method overridden in a subclass is read
    from the subclass, so an override without a decorator declares nothing. A static or class
    method is read through its descriptor; nothing is looked up on an instance, so no property
    runs.
    """
    found: dict[str, tuple[JinjaCallableMarker, ...]] = {}
    for klass in reversed(cls.__mro__):
        # A class namespace holds anything; each value is only probed for markers.
        namespace = cast("Mapping[str, object]", vars(klass))
        for attribute, value in namespace.items():
            # A static or class method holds the function its markers were attached to.
            function: object = getattr(value, "__func__", value)
            markers = JinjaCallableMarker.attached_to(function)
            if markers:
                found[attribute] = markers
            else:
                _ = found.pop(attribute, None)
    return dict(sorted(found.items()))


def jinja_callables_declared_on(obj: object) -> tuple[JinjaCallableMarker, ...]:
    """Return every filter, function and test declared on the methods of ``obj``.

    A reader for
    :meth:`~xtr_dependency_injection.ContainerBuilder.register_attribute_for_autoconfiguration`:
    the callback runs once per marker, so a class declaring several gets the callback several
    times. Anything but a class declares none.
    """
    if not isinstance(obj, type):
        return ()
    return tuple(
        marker for markers in jinja_callable_methods_of(obj).values() for marker in markers
    )

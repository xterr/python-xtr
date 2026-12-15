"""The declarations a service writes on its own methods to reach templates.

``as_jinja_filter``, ``as_jinja_function`` and ``as_jinja_test`` each declare a method a
filter (``value|name``), a function (``name(...)``) or a test (``value is name``)::

    class Formatting:
        @as_jinja_filter(name="shout")
        def upper(self, value: str) -> str:
            return value.upper()

Each records a :class:`JinjaCallableMarker` on the method; nothing is registered anywhere.
:class:`~xtr_jinja.extension.AttributeExtension` turns a service's marked methods into an
extension, and :func:`jinja_callables_declared_on` finds the classes declaring any.
"""

from __future__ import annotations

from .as_jinja_filter import as_jinja_filter
from .as_jinja_function import as_jinja_function
from .as_jinja_test import as_jinja_test
from .jinja_callable_marker import JinjaCallableKind, JinjaCallableMarker
from .jinja_callables_declared_on import jinja_callable_methods_of, jinja_callables_declared_on

__all__ = [
    "JinjaCallableKind",
    "JinjaCallableMarker",
    "as_jinja_filter",
    "as_jinja_function",
    "as_jinja_test",
    "jinja_callable_methods_of",
    "jinja_callables_declared_on",
]

"""What adds filters, functions, tests, variables and tags to the template environment.

An extension is an :class:`ExtensionInterface`: a subclass of :class:`AbstractExtension`
overriding the getters for what it adds, or an :class:`AttributeExtension` built from a
service whose methods are declared with the decorators of :mod:`xtr_jinja.decorator`.
"""

from __future__ import annotations

from .abstract_extension import AbstractExtension
from .attribute_extension import AttributeExtension
from .extension_interface import ExtensionInterface

__all__ = ["AbstractExtension", "AttributeExtension", "ExtensionInterface"]

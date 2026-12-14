"""Handing the template environment every ``jinja.extension`` service."""

from __future__ import annotations

from typing import Final, final

import jinja2
from xtr_dependency_injection import ContainerBuilder, alias_by_priority

from xtr_jinja.extension import ExtensionInterface

__all__ = ["EXTENSION_TAG", "EnvironmentPass"]

EXTENSION_TAG: Final = "jinja.extension"
"""The tag of an extension the environment is built with; an optional ``priority``, higher first.

A service subclassing :class:`~xtr_jinja.extension.AbstractExtension` carries it without being
told.
"""


@final
class EnvironmentPass:
    """Hands the environment every service tagged :data:`EXTENSION_TAG`, highest priority first.

    Runs after every bundle's ``process`` hook, so an extension a bundle registers there is
    read like any other. The environment builds them when it is built itself, never before.
    """

    __slots__ = ()

    def process(self, builder: ContainerBuilder) -> None:
        """Alias every tagged extension, in priority order, and give the environment their names.

        Raises:
            InvalidDefinitionError: When a tag's ``priority`` is not an integer.
        """
        names = alias_by_priority(builder, EXTENSION_TAG, ExtensionInterface)
        _ = builder.get_definition(jinja2.Environment).set_argument("extension_names", names)

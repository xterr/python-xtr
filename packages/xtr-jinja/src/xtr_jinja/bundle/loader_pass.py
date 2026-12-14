"""Picking the loader the template environment reads templates through."""

from __future__ import annotations

from typing import Final, final

import jinja2
from xtr_dependency_injection import ContainerBuilder, alias_by_priority

from xtr_jinja.exception import LogicError

__all__ = ["LOADER_TAG", "LoaderPass"]

LOADER_TAG: Final = "jinja.loader"
"""The tag of a template loader; an optional ``priority``, higher searched first.

The bundle's :class:`~xtr_jinja.loader.FilesystemLoader` carries it with priority 0.
"""


@final
class LoaderPass:
    """Makes the loaders tagged :data:`LOADER_TAG` the environment's ``jinja2.BaseLoader``.

    A single loader is the environment's own; several are searched one after the other,
    highest priority first, by a ``jinja2.ChoiceLoader``.
    """

    __slots__ = ()

    def process(self, builder: ContainerBuilder) -> None:
        """Alias the environment's loader to the tagged one, or to a chain of them.

        Raises:
            LogicError: When no service is tagged :data:`LOADER_TAG`.
            InvalidDefinitionError: When a tag's ``priority`` is not an integer.
        """
        tagged = list(builder.find_tagged_service_ids(LOADER_TAG))
        if not tagged:
            raise LogicError(
                f'No template loader: tag at least one loader service with "{LOADER_TAG}".'
            )
        if len(tagged) == 1:
            [(service, qualifier)] = tagged
            builder.set_alias(jinja2.BaseLoader, service, target_qualifier=qualifier)
            return
        names = alias_by_priority(builder, LOADER_TAG, jinja2.BaseLoader)
        _ = builder.get_definition(jinja2.ChoiceLoader).set_argument("loader_names", names)
        builder.set_alias(jinja2.BaseLoader, jinja2.ChoiceLoader)

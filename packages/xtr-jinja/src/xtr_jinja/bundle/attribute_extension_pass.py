"""Making an extension of every service declaring template callables on its methods."""

from __future__ import annotations

from collections.abc import Callable, Hashable
from typing import Annotated, Final, final

from xtr_dependency_injection import (
    ContainerBuilder,
    Definition,
    Origin,
    ServiceConfigurator,
    Target,
    named_factory,
    qualified_name,
)

from xtr_jinja.decorator import jinja_callables_declared_on
from xtr_jinja.extension import AbstractExtension, AttributeExtension

from .environment_pass import EXTENSION_TAG

__all__ = ["ATTRIBUTE_EXTENSION_TAG", "AttributeExtensionPass"]

ATTRIBUTE_EXTENSION_TAG: Final = "jinja.attribute_extension"
"""The tag of a service whose decorated methods are filters, functions or tests.

A scanned class declaring one with ``as_jinja_filter``, ``as_jinja_function`` or
``as_jinja_test`` is registered and carries it without being told.
"""

_ORIGIN: Final = Origin("bundle", "jinja")


@final
class AttributeExtensionPass:
    """Wraps every service tagged :data:`ATTRIBUTE_EXTENSION_TAG` in an extension.

    Each becomes an :class:`~xtr_jinja.extension.AttributeExtension` tagged
    :data:`~xtr_jinja.bundle.environment_pass.EXTENSION_TAG`, built from the service when the
    environment is.
    """

    __slots__ = ()

    @staticmethod
    def classes_declaring_callables(candidate: object) -> tuple[type[object], ...]:
        """The autoconfiguration reader: ``candidate`` itself, when its methods declare any.

        Read once per class, however many it declares. An extension class answers with its
        own getters, so the decorators on its methods are left to them.
        """
        if not isinstance(candidate, type):
            return ()
        declaring: type[object] = candidate
        if issubclass(declaring, AbstractExtension) or not jinja_callables_declared_on(declaring):
            return ()
        return (declaring,)

    @staticmethod
    def autoconfigure_from_attribute(
        candidate: object, declaring: type, services: ServiceConfigurator
    ) -> None:
        """The autoconfiguration callback: register ``declaring`` and tag it.

        A class the application registered already is tagged as it stands.
        """
        del candidate
        _ = services.set(declaring).add_tag(ATTRIBUTE_EXTENSION_TAG)

    def process(self, builder: ContainerBuilder) -> None:
        """Register an extension, tagged for the environment, for every tagged service."""
        for declaring, qualifier in builder.find_tagged_service_ids(ATTRIBUTE_EXTENSION_TAG):
            name = f"{ATTRIBUTE_EXTENSION_TAG}.{qualified_name(declaring)}"
            definition = Definition(
                (AttributeExtension, name if qualifier is None else f"{name}.{qualifier}"),
                _attribute_extension(declaring, qualifier),
                "factory",
                "singleton",
                _ORIGIN,
            )
            _ = builder.set_definition(definition).add_tag(EXTENSION_TAG)


def _attribute_extension(declaring: type, qualifier: Hashable | None) -> Callable[..., object]:
    """Return the factory of the extension the service ``(declaring, qualifier)`` makes.

    The container reads which service to hand it from its annotations, so they are written
    for this service alone, on a function made for it.
    """

    def attribute_extension(service: object) -> AttributeExtension:
        return AttributeExtension(service)

    service: object = declaring
    if qualifier is not None:
        service = Annotated[declaring, Target(qualifier)]  # ty: ignore[invalid-type-form] -- runtime marker
    attribute_extension.__annotations__ = {"service": service, "return": AttributeExtension}
    return named_factory(attribute_extension, f"jinja_attribute_extension_{declaring.__name__}")

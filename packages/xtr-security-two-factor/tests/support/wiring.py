"""A configurator and a builder for wiring code exercised without a kernel."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["NO_PEERS", "RecordedDefinition", "RecordingConfigurator", "with_peers"]


@final
class RecordedDefinition:
    """One service a configurator was asked to register, and the tags it was given."""

    def __init__(
        self,
        provider: Callable[..., object],
        qualifier: Hashable | None,
        lifetime: str,
    ) -> None:
        """Record what the service is built by, its qualifier and its lifetime."""
        self.provider = provider
        self.qualifier = qualifier
        self.lifetime = lifetime
        self.tags: list[tuple[str, dict[str, object]]] = []

    @property
    def service_type(self) -> type:
        """Return the type the service is registered as: the class, or what the factory returns."""
        if isinstance(self.provider, type):
            return self.provider
        return cast("type", self.provider.__annotations__["return"])

    @property
    def key(self) -> tuple[type, Hashable | None]:
        """Return the key the service is registered under, as the container keys it."""
        return (self.service_type, self.qualifier)

    def add_tag(self, name: str, **attributes: object) -> RecordedDefinition:
        """Record the tag ``name`` with ``attributes``, and return this definition."""
        self.tags.append((name, attributes))
        return self


@final
class RecordingConfigurator:
    """Takes every service registered, keeping each one in order; builds nothing."""

    def __init__(self) -> None:
        """Start with no service registered."""
        self.definitions: list[RecordedDefinition] = []

    def set(
        self,
        target: Callable[..., object],
        /,
        *,
        qualifier: Hashable | None = None,
        lifetime: str = "singleton",
    ) -> RecordedDefinition:
        """Record ``target`` as a service under ``qualifier``, and return its definition."""
        definition = RecordedDefinition(target, qualifier, lifetime)
        self.definitions.append(definition)
        return definition

    def registered(self, service_type: type, qualifier: Hashable | None) -> RecordedDefinition:
        """Return the service registered as ``service_type`` under ``qualifier``.

        Raises:
            LookupError: When none was.
        """
        for definition in self.definitions:
            if definition.key == (service_type, qualifier):
                return definition
        message = f"No {service_type.__qualname__} was registered under {qualifier!r}."
        raise LookupError(message)

    def as_configurator(self) -> ServiceConfigurator:
        """Return this recorder where wiring code asks for a configurator."""
        return cast("ServiceConfigurator", cast("object", self))


@final
class _Peers:
    """Answers ``kernel.bundles`` as the names given, which is all ``bundle_active`` reads."""

    def __init__(self, names: tuple[str, ...]) -> None:
        self._bundles = dict.fromkeys(names, True)

    def has_parameter(self, name: str) -> bool:
        return name == "kernel.bundles" and bool(self._bundles)

    def get_parameter(self, name: str) -> object:
        del name
        return self._bundles


def with_peers(*names: str) -> ContainerBuilder:
    """Return a builder on which exactly the bundles ``names`` are active."""
    return cast("ContainerBuilder", cast("object", _Peers(names)))


NO_PEERS = with_peers()
"""A builder on which no peer bundle is active."""

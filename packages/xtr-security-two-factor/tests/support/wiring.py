"""A configurator and a builder for wiring code exercised without a kernel."""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

from xtr_security.bundle import SecurityConfig

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable, Mapping

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceLocator

__all__ = [
    "NO_PEERS",
    "KeyedServiceLocator",
    "OneServiceLocator",
    "RecordedDefinition",
    "RecordingConfigurator",
    "an_empty_locator",
    "with_peers",
    "with_security",
]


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
        self.arguments: dict[str, object] = {}
        self.decorates: type | None = None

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

    def set_argument(self, name: str, value: object, /) -> RecordedDefinition:
        """Record ``value`` as the argument ``name`` is given, and return this definition."""
        self.arguments[name] = value
        return self

    def set_decorated_service(self, target: type, /) -> RecordedDefinition:
        """Record ``target`` as the service this one decorates, and return this definition."""
        self.decorates = target
        return self


@final
class RecordingConfigurator:
    """Takes every service, alias and module registered, keeping each in order; builds nothing."""

    def __init__(self) -> None:
        """Start with nothing registered."""
        self.definitions: list[RecordedDefinition] = []
        self.instances: dict[tuple[type, Hashable | None], object] = {}
        self.aliases: dict[tuple[type, Hashable | None], tuple[type, Hashable | None]] = {}
        self.loaded: list[str] = []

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

    def instance(self, obj: object, /, *, qualifier: Hashable | None = None) -> RecordedDefinition:
        """Record ``obj`` itself as a service of its type under ``qualifier``."""
        self.instances[(type(obj), qualifier)] = obj
        definition = RecordedDefinition(type(obj), qualifier, "singleton")
        self.definitions.append(definition)
        return definition

    def alias(
        self,
        alias: type,
        target: type,
        /,
        *,
        alias_qualifier: Hashable | None = None,
        target_qualifier: Hashable | None = None,
    ) -> None:
        """Record ``alias`` under ``alias_qualifier`` as reaching ``target``."""
        self.aliases[(alias, alias_qualifier)] = (target, target_qualifier)

    def load(self, *resources: str) -> None:
        """Record the modules asked to be scanned, in order."""
        self.loaded.extend(resources)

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
class OneServiceLocator[T]:
    """Hands out one unqualified service, as a locator over it does, counting each time it is asked.

    A service registered under no qualifier is the one a locator holds under
    the key ``None``; any other key is no service of it.
    """

    def __init__(self, service: T) -> None:
        """Hold ``service``, asked for nothing yet."""
        self._service = service
        self.asked = 0

    def __contains__(self, key: object) -> bool:
        """Tell whether ``key`` names the service held: only ``None`` does."""
        return key is None

    async def get(self, key: Hashable | None) -> T:
        """Return the service held under ``key``, counting the ask.

        Raises:
            LookupError: When ``key`` is not ``None``.
        """
        self.asked += 1
        if key is not None:
            message = f"No service is held under {key!r}."
            raise LookupError(message)
        return self._service

    def as_locator(self) -> ServiceLocator[T]:
        """Return this fake where wiring code asks for a locator."""
        return cast("ServiceLocator[T]", cast("object", self))


@final
class KeyedServiceLocator[T]:
    """Hands out the services it holds by the key each is held under, as a locator does."""

    def __init__(self, services: Mapping[Hashable | None, T]) -> None:
        """Hold ``services``, each under its key."""
        self._services = dict(services)

    def __contains__(self, key: object) -> bool:
        """Tell whether a service is held under ``key``."""
        return key in self._services

    async def get(self, key: Hashable | None) -> T:
        """Return the service held under ``key``.

        Raises:
            LookupError: When none is.
        """
        if key not in self._services:
            message = f"No service is held under {key!r}."
            raise LookupError(message)
        return self._services[key]

    def as_locator(self) -> ServiceLocator[T]:
        """Return this fake where wiring code asks for a locator."""
        return cast("ServiceLocator[T]", cast("object", self))


@final
class _EmptyServiceLocator:
    """Holds no service, as a locator over a type nothing registered does."""

    def __contains__(self, key: object) -> bool:
        """Tell that no key names a service here."""
        del key
        return False

    async def get(self, key: Hashable | None) -> object:
        """Refuse every key.

        Raises:
            LookupError: Always.
        """
        message = f"No service is held under {key!r}."
        raise LookupError(message)


def an_empty_locator[T](held: type[T]) -> ServiceLocator[T]:
    """Return a locator over ``held`` holding no service: one over a type nothing registered."""
    del held
    return cast("ServiceLocator[T]", cast("object", _EmptyServiceLocator()))


@final
class _Builder:
    """Answers ``kernel.bundles`` as the names given, the security configuration, and parameters.

    The bundles are all ``bundle_active`` reads; the configuration is what
    a factory reads the firewall it builds from; a parameter set is kept, and
    answered when asked for.
    """

    def __init__(self, names: tuple[str, ...], security: SecurityConfig) -> None:
        self._parameters: dict[str, object] = {}
        if names:
            self._parameters["kernel.bundles"] = dict.fromkeys(names, True)
        self._security = security

    def has_parameter(self, name: str) -> bool:
        return name in self._parameters

    def get_parameter(self, name: str) -> object:
        return self._parameters[name]

    def set_parameter(self, name: str, value: object, /) -> None:
        self._parameters[name] = value

    def get_extension_config(self, bundle: object) -> object:
        if bundle not in (SecurityConfig, "security"):
            message = f"Only the security configuration is known here, not {bundle!r}."
            raise LookupError(message)
        return self._security


def with_peers(*names: str) -> ContainerBuilder:
    """Return a builder on which exactly the bundles ``names`` are active, configuring nothing."""
    return with_security(SecurityConfig(), *names)


def with_security(security: SecurityConfig, *names: str) -> ContainerBuilder:
    """Return a builder configuring ``security``, with exactly the bundles ``names`` active."""
    return cast("ContainerBuilder", cast("object", _Builder(names, security)))


NO_PEERS = with_peers()
"""A builder on which no peer bundle is active."""

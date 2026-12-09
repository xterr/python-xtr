"""A configurator and a builder for wiring code run without a kernel.

The configurator records each service, instance, alias and scan it is asked
for, and builds nothing; a test reads what was registered and calls a factory
itself. The builder answers what wiring code reads of a build — the bundles
active, the configurations, the services registered — and keeps every
parameter a step sets.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final

from xtr_security.bundle import SecurityConfig

from xtr_security_webauthn.bundle import WebauthnConfig

if TYPE_CHECKING:
    from collections.abc import Callable, Hashable

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["RecordedDefinition", "RecordingBuilder", "RecordingConfigurator"]


@final
class RecordedDefinition:
    """One service registered: what builds it, under which qualifier, how long it lives."""

    def __init__(
        self, provider: Callable[..., object], qualifier: Hashable | None, lifetime: str
    ) -> None:
        """Record ``provider`` under ``qualifier``, living ``lifetime``; no tag, no argument."""
        self.provider = provider
        self.qualifier = qualifier
        self.lifetime = lifetime
        self.tags: list[tuple[str, dict[str, object]]] = []
        self.arguments: dict[str, object] = {}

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

    @property
    def parameters(self) -> dict[str, object]:
        """Return what a factory's parameters are annotated with: what the container fills."""
        annotations = cast("dict[str, object]", self.provider.__annotations__)
        return {name: hint for name, hint in annotations.items() if name != "return"}

    def add_tag(self, name: str, **attributes: object) -> RecordedDefinition:
        """Record the tag ``name`` with ``attributes``; return this definition."""
        self.tags.append((name, attributes))
        return self

    def set_argument(self, name: str, value: object, /) -> RecordedDefinition:
        """Record ``value`` as the argument ``name`` is given; return this definition."""
        self.arguments[name] = value
        return self


@final
class RecordingConfigurator:
    """Takes every service, instance, alias and scan registered, in order; builds nothing."""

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
        """Record ``target`` as a service under ``qualifier``; return its definition."""
        definition = RecordedDefinition(target, qualifier, lifetime)
        self.definitions.append(definition)
        return definition

    def instance(self, obj: object, /, *, qualifier: Hashable | None = None) -> RecordedDefinition:
        """Record ``obj`` itself as the service of its type under ``qualifier``."""
        self.instances[(type(obj), qualifier)] = obj
        return self.set(type(obj), qualifier=qualifier)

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

    def registered(
        self, service_type: type, qualifier: Hashable | None = None
    ) -> RecordedDefinition:
        """Return the service registered as ``service_type`` under ``qualifier``.

        Raises:
            LookupError: When none was.
        """
        for definition in self.definitions:
            if definition.key == (service_type, qualifier):
                return definition
        message = f"No {service_type.__qualname__} was registered under {qualifier!r}."
        raise LookupError(message)

    def types(self) -> list[type]:
        """Return the type of every service registered, in order."""
        return [definition.service_type for definition in self.definitions]

    def as_configurator(self) -> ServiceConfigurator:
        """Return this recorder where wiring code asks for a configurator."""
        return cast("ServiceConfigurator", cast("object", self))


@final
class RecordingBuilder:
    """A build with exactly the bundles named active, the configurations given, and services."""

    def __init__(
        self,
        *bundles: str,
        security: SecurityConfig | None = None,
        webauthn: WebauthnConfig | None = None,
        registered: tuple[type, ...] = (),
    ) -> None:
        """Answer ``bundles`` as the active ones, and ``registered`` as the services there."""
        self.parameters: dict[str, object] = {"kernel.bundles": dict.fromkeys(bundles, True)}
        self._security = security if security is not None else SecurityConfig()
        self._webauthn = webauthn if webauthn is not None else WebauthnConfig()
        self._registered = registered

    def has_parameter(self, name: str) -> bool:
        """Tell whether the parameter ``name`` is set."""
        return name in self.parameters

    def get_parameter(self, name: str) -> object:
        """Return the parameter ``name``."""
        return self.parameters[name]

    def set_parameter(self, name: str, value: object, /) -> None:
        """Keep ``value`` as the parameter ``name``."""
        self.parameters[name] = value

    def get_extension_config(self, config: type) -> object:
        """Return the passkey bundle's configuration, or else the security bundle's."""
        return self._webauthn if config is WebauthnConfig else self._security

    def has(self, service: type) -> bool:
        """Tell whether ``service`` is registered."""
        return service in self._registered

    def as_builder(self) -> ContainerBuilder:
        """Return this build where wiring code asks for a builder."""
        return cast("ContainerBuilder", cast("object", self))

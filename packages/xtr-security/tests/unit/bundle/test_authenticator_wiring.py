"""The authenticator wiring gathers the firewall listeners an authenticator factory contributes.

``register_authenticators`` is driven against a configurator that takes only the
aliases the wiring makes, with factories recording what they are handed: a
factory implementing ``FirewallListenerFactoryInterface`` is asked for its
listeners right after its authenticators, with what they were created from, and
the qualifiers it answers come back gathered in the order the factories run.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, cast, final, override

from tests.support.builders import NO_PEERS
from xtr_security.bundle import SecurityConfig
from xtr_security.bundle._authenticator_wiring import register_authenticators
from xtr_security.factory import AuthenticatorFactoryInterface, FirewallListenerFactoryInterface
from xtr_security.firewall_config import FirewallConfig

if TYPE_CHECKING:
    from collections.abc import Hashable, Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator, ServiceKey


@final
class _Configurator:
    """A stand-in configurator taking the aliases the wiring makes, and nothing else."""

    __slots__ = ()

    def alias(
        self,
        alias: type,
        target: type,
        /,
        *,
        alias_qualifier: Hashable | None = None,
        target_qualifier: Hashable | None = None,
    ) -> None:
        del alias, target, alias_qualifier, target_qualifier


@final
class _HighConfig:
    """The configuration of a factory whose authenticators run first."""


@final
class _LowConfig:
    """The configuration of a factory whose authenticators run last."""


class _RecordingFactory(AuthenticatorFactoryInterface):
    """An authenticator factory registering one authenticator, recording each call it gets."""

    _config_type: type
    _priority: int
    calls: list[tuple[str, object, object, str, object]]

    def __init__(self, config_type: type, priority: int = 0) -> None:
        self._config_type = config_type
        self._priority = priority
        self.calls = []

    @property
    @override
    def key(self) -> str:
        return self._config_type.__name__

    @property
    @override
    def priority(self) -> int:
        return self._priority

    @property
    @override
    def config_type(self) -> type:
        return self._config_type

    @override
    def create_authenticator(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
        user_provider: ServiceKey | None,
    ) -> Sequence[ServiceKey]:
        del user_provider
        self.calls.append(("create_authenticator", services, builder, firewall_name, config))
        return ((object, f"{firewall_name}#{self.key}"),)


@final
class _ContributingFactory(_RecordingFactory, FirewallListenerFactoryInterface):
    """A recording factory that also contributes one firewall listener per configuration."""

    @override
    def create_listeners(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
    ) -> Sequence[str]:
        self.calls.append(("create_listeners", services, builder, firewall_name, config))
        return (f"{firewall_name}#{self.key}#listener",)


def _register(
    firewall: FirewallConfig,
    *factories: AuthenticatorFactoryInterface,
    services: _Configurator | None = None,
) -> tuple[tuple[str, ...], str | None, tuple[str, ...]]:
    """Register ``firewall``'s authenticators as the firewall ``api``, over ``factories``."""
    configurator = _Configurator() if services is None else services
    return register_authenticators(
        cast("ServiceConfigurator", cast("object", configurator)),
        SecurityConfig(authenticator_factories=factories),
        "api",
        firewall,
        "users",
        builder=NO_PEERS,
    )


def test_the_listeners_a_factory_contributes_are_returned() -> None:
    factory = _ContributingFactory(_HighConfig)

    _, _, listeners = _register(FirewallConfig(authenticators=(_HighConfig(),)), factory)

    assert listeners == ("api#_HighConfig#listener",)


def test_a_factory_contributes_its_listeners_after_its_authenticators() -> None:
    factory = _ContributingFactory(_HighConfig)

    _ = _register(FirewallConfig(authenticators=(_HighConfig(),)), factory)

    assert [call[0] for call in factory.calls] == ["create_authenticator", "create_listeners"]


def test_a_factory_contributes_its_listeners_from_what_built_its_authenticators() -> None:
    config = _HighConfig()
    services = _Configurator()
    factory = _ContributingFactory(_HighConfig)

    _ = _register(FirewallConfig(authenticators=(config,)), factory, services=services)

    authenticators, listeners = factory.calls
    assert listeners[1:] == authenticators[1:]
    assert listeners[1] is services
    assert listeners[4] is config


def test_a_factory_contributing_no_listener_adds_none() -> None:
    factory = _RecordingFactory(_HighConfig)

    _, _, listeners = _register(FirewallConfig(authenticators=(_HighConfig(),)), factory)

    assert listeners == ()


def test_contributed_listeners_are_gathered_in_the_order_the_factories_run() -> None:
    low = _ContributingFactory(_LowConfig, priority=-100)
    high = _ContributingFactory(_HighConfig, priority=100)

    _, _, listeners = _register(
        FirewallConfig(authenticators=(_LowConfig(), _HighConfig())), low, high
    )

    assert listeners == ("api#_HighConfig#listener", "api#_LowConfig#listener")

"""The firewall-listener factory interface is a runtime-checkable protocol."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

from xtr_security.bundle import FirewallListenerFactoryInterface, SecurityConfig

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator


@final
class _ContributingFactory:
    """A factory answering ``create_listeners`` without inheriting the interface."""

    __slots__ = ()

    def create_listeners(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
    ) -> Sequence[str]:
        del services, builder, config
        return (f"{firewall_name}#listener",)


def test_a_factory_answering_create_listeners_is_an_instance_of_the_interface() -> None:
    assert isinstance(_ContributingFactory(), FirewallListenerFactoryInterface)


def test_no_built_in_authenticator_factory_contributes_listeners() -> None:
    assert not any(
        isinstance(factory, FirewallListenerFactoryInterface)
        for factory in SecurityConfig().authenticator_factories
    )


def test_a_plain_object_is_not() -> None:
    assert not isinstance(object(), FirewallListenerFactoryInterface)

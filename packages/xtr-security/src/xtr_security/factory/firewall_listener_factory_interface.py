"""What an authenticator factory implements to add steps to its firewall's listener chain.

Some kinds of authenticator need more than an authenticator: a second step of a
sign-in also needs a firewall listener that holds a half-signed-in request back
until the step is done. A factory implementing this protocol beside
:class:`~xtr_security.factory.authenticator_factory_interface.AuthenticatorFactoryInterface`
registers those listeners for every firewall that lists its authenticator, so an
application configuring the authenticator never names them itself.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["FirewallListenerFactoryInterface"]


@runtime_checkable
class FirewallListenerFactoryInterface(Protocol):
    """Registers the firewall listeners one authenticator configuration needs.

    The bundle asks a matched authenticator factory implementing this for its
    listeners right after its ``create_authenticator``, handing it the same
    services, builder, firewall name and configuration instance — once for each
    configuration of its ``config_type`` a firewall lists, and for no other
    firewall: one without the authenticator carries none of its listeners.

    Each listener is registered under its own class — the class itself, or a
    factory function annotated to return it — and aliased under
    :class:`~xtr_security_http.firewall.firewall_listener_interface.FirewallListenerInterface`
    with the qualifier answered for it::

        _ = services.set(SecondStepListener, qualifier=qualifier, lifetime="scoped")
        services.alias(
            FirewallListenerInterface,
            SecondStepListener,
            alias_qualifier=qualifier,
            target_qualifier=qualifier,
        )

    The bundle's sorting pass finds a listener through that alias alone, and
    reads its ``get_priority()`` and ``@FirewallListenerOrder`` declaration
    off the registered class without building it, so a qualifier no listener
    is aliased under fails the build, naming the firewall. A qualifier names
    one service in the whole application: it carries the firewall's name. A
    listener reading the request's services — the token storage — is
    registered ``lifetime="scoped"``.

    The qualifiers join the firewall's chain behind the bundle's own steps and
    ahead of the listeners the firewall's ``listeners`` names, gathered in
    the order the factories' authenticators run; the sorting pass then orders
    the whole chain by priority — the gathering order only settles a tie — and
    by the neighbours each listener declares.
    """

    def create_listeners(
        self,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
        firewall_name: str,
        config: object,
    ) -> Sequence[str]:
        """Register the firewall listeners ``config`` needs, and return their qualifiers.

        Args:
            services: Where the listener services are registered.
            builder: The container builder, for reading other definitions.
            firewall_name: The firewall whose chain the listeners join.
            config: The authenticator configuration, the same instance the
                factory's ``create_authenticator`` was handed.

        Returns:
            The qualifiers the listeners are aliased under
            ``FirewallListenerInterface`` with, in the order they are gathered.
        """
        ...

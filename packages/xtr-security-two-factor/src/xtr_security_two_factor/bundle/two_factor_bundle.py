"""The xtr-security-two-factor bundle: a second sign-in step on the security family.

Reads a :class:`TwoFactorConfig` and registers what every firewall's second
step is built over — the providers and the conditions, the initiator, the
pending token's factory, the decider, the context factory, the voter granting a
pending sign-in its own paths, the decoration of the trust resolver and the
listener keeping a pending sign-in signed in across its user's reloads — and,
through the security family's factory seam, the authenticator keyed
``two_factor``, so a firewall gains the step by listing a
:class:`~xtr_security_two_factor.bundle.TwoFactorAuthenticatorConfig`.

It builds and boots with no configuration at all: no firewall asks for a second
step until the application lists one, and a setting only the application can
supply — the throttling's secret, where the users' second factors live — is
checked where it is used: the first time a code is counted, the first time a
store is asked for.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_dependency_injection import Bundle, as_bundle, required_bundle

from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,
)
from xtr_security_two_factor.decorator.as_two_factor_provider import (
    TWO_FACTOR_PROVIDER_TAG,
    two_factor_providers_declared_on,
)

from ._persistence_wiring import PersistenceWiring
from ._refusals import refuse_unservable_firewalls
from ._shared_services import register_shared_services
from ._tagged_services import TWO_FACTOR_CONDITION_TAG, offer_conditions, offer_providers
from .two_factor_config import TwoFactorConfig

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, Definition, ServiceConfigurator

__all__ = ["TwoFactorBundle"]


@final
@required_bundle("xtr_security.bundle:SecurityBundle")
@required_bundle("xtr_clock.bundle:ClockBundle")
@required_bundle("xtr_event_dispatcher.bundle:EventDispatcherBundle")
@required_bundle("xtr_http_kernel.bundle:HttpKernelBundle")
# Harmless to activate: with it, a firewall's code counts lock across processes.
@required_bundle("xtr_lock.bundle:LockBundle", ignore_on_invalid=True)
@as_bundle("two_factor", config=TwoFactorConfig)
class TwoFactorBundle(Bundle[TwoFactorConfig]):
    """Registers the second step's shared services and opens the firewall key ``two_factor``.

    Requires the security, clock, event-dispatcher and HTTP-kernel bundles:
    listing this one brings the security family along, a pending sign-in's
    start is read off the clock, the step's moments are announced on the
    dispatcher, and its answers are sent through the kernel. The lock bundle
    comes along when its package is installed, so the throttling of a
    firewall's codes locks across processes.

    Each peer is named by its ``"module:Class"`` string, so a peer that is not
    installed is reported by name as the kernel resolves the bundles.
    """

    __slots__ = ("_persistence",)

    def __init__(self) -> None:
        """Hold the persistence wiring, which spans two of the hooks below."""
        self._persistence = PersistenceWiring()

    @override
    def build(self, builder: ContainerBuilder) -> None:
        """Register every declared provider, and tag every condition.

        A class declared with ``@as_two_factor_provider`` is registered once
        and tagged under each name it was declared under; a service whose
        class derives from
        :class:`~xtr_security_two_factor.condition.TwoFactorConditionInterface`
        is tagged a condition.
        """
        declared: dict[type, Definition] = {}

        def register_provider(obj: object, alias: object, services: ServiceConfigurator) -> None:
            if not isinstance(obj, type):
                return
            definition = declared.get(obj)
            if definition is None:
                definition = services.set(obj)
                declared[obj] = definition
            _ = definition.add_tag(TWO_FACTOR_PROVIDER_TAG, alias=alias)

        builder.register_attribute_for_autoconfiguration(
            two_factor_providers_declared_on,
            register_provider,
        )
        _ = builder.register_for_autoconfiguration(TwoFactorConditionInterface).add_tag(
            TWO_FACTOR_CONDITION_TAG,
        )

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        """Add the ``two_factor`` authenticator factory to security."""
        from xtr_security.bundle import (  # noqa: PLC0415 -- an active security bundle pulls this one in
            add_authenticator_factory,
        )

        from xtr_security_two_factor.factory.two_factor_factory import (  # noqa: PLC0415 -- the factory reads this package's configuration, imported where it is used
            TwoFactorFactory,
        )

        builder.prepend_extension_config("security", add_authenticator_factory(TwoFactorFactory()))

    @override
    def load_extension(
        self,
        config: TwoFactorConfig,
        services: ServiceConfigurator,
        builder: ContainerBuilder,
    ) -> None:
        """Register what every firewall's second step is built over, and where it keeps factors."""
        del builder
        register_shared_services(services, config)
        self._persistence.register(config, services)

    @override
    def process(self, builder: ContainerBuilder) -> None:
        """Refuse what the second step cannot serve, then hand the registries their members.

        Runs once every bundle and the application registered their services,
        so a storage, a store, a provider or a condition the application
        registers itself counts.

        Raises:
            InvalidConfigurationError: When a firewall runs the second step
                without a session; when its throttling has no
                ``StorageInterface`` service to count in; when its code form
                carries a forgery token nothing on the firewall checks; when a
                store the application named under ``persistence`` is not a
                registered service; or when a provider's tag names none, or two
                providers share a name.
        """
        refuse_unservable_firewalls(builder)
        self._persistence.refuse_what_nothing_can_serve(builder)
        offer_providers(builder)
        offer_conditions(builder)

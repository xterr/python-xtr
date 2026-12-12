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

from typing import TYPE_CHECKING, Final, final, override

from xtr_dependency_injection import Bundle, as_bundle, bundle_active, required_bundle

from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,
)
from xtr_security_two_factor.decorator.as_two_factor_provider import (
    TWO_FACTOR_PROVIDER_TAG,
    two_factor_providers_declared_on,
)
from xtr_security_two_factor.decorator.two_factor_provider_declaration import (
    TwoFactorProviderDeclaration,
)

from ._backup_code_wiring import register_backup_codes
from ._command_wiring import register_commands
from ._email_wiring import refuse_what_email_cannot_serve, register_email
from ._persistence_wiring import PersistenceWiring
from ._refusals import refuse_unservable_firewalls
from ._route_wiring import register_routes
from ._second_factor_methods import settle_second_factor_methods
from ._shared_services import register_shared_services
from ._tagged_services import TWO_FACTOR_CONDITION_TAG, offer_conditions, offer_providers
from ._totp_wiring import register_totp
from ._trusted_device_wiring import register_trusted_devices
from .two_factor_config import TwoFactorConfig

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, Definition, ServiceConfigurator

__all__ = ["TwoFactorBundle"]

#: Where the mappings pass runs: after every bundle's own ``process`` (at
#: -10000), so a database persistence with no orm bundle to read it through is
#: reported by this bundle's refusal, and the tables are loaded once every
#: setting the driver is built from is final.
_PASS_PRIORITY: Final = -10100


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

    The orm bundle is never brought along — keeping the users' factors in a
    database is the application's choice, and listing it would register
    connections for an application keeping them in memory — so it is probed:
    a database persistence with the orm bundle inactive is refused, naming the
    bundle and the package's ``orm`` extra. Nor is the mailer bundle — how
    an application sends mail is its own to set up — so it is probed too:
    codes by email with neither it nor a mailer of the application's own are
    refused, naming the bundle and the package's ``mailer`` extra. Nor is the
    console bundle — a console kept to development must stay there — so it is
    probed as well: with it active, the commands of the factors offered are
    registered.

    Each peer is named by its ``"module:Class"`` string, so a peer that is not
    installed is reported by name as the kernel resolves the bundles.
    """

    __slots__ = ("_persistence",)

    def __init__(self) -> None:
        """Hold the persistence wiring, which spans two of the hooks below."""
        self._persistence = PersistenceWiring()

    @override
    def build(self, builder: ContainerBuilder) -> None:
        """Register every declared provider, tag every condition, and add the mappings pass.

        A class declared with ``@as_two_factor_provider`` is registered once
        and tagged under each name it was declared under, with the method it
        was declared with; a service whose
        class derives from
        :class:`~xtr_security_two_factor.condition.TwoFactorConditionInterface`
        is tagged a condition. With the orm bundle active, the pass loading the
        tables of a database persistence is added; it loads nothing unless the
        configuration chooses one.
        """
        declared: dict[type, Definition] = {}

        def register_provider(
            obj: object,
            declaration: object,
            services: ServiceConfigurator,
        ) -> None:
            if not isinstance(obj, type) or not isinstance(
                declaration,
                TwoFactorProviderDeclaration,
            ):
                return
            definition = declared.get(obj)
            if definition is None:
                definition = services.set(obj)
                declared[obj] = definition
            _ = definition.add_tag(
                TWO_FACTOR_PROVIDER_TAG,
                alias=declaration.alias,
                method=declaration.method,
            )

        builder.register_attribute_for_autoconfiguration(
            two_factor_providers_declared_on,
            register_provider,
        )
        _ = builder.register_for_autoconfiguration(TwoFactorConditionInterface).add_tag(
            TWO_FACTOR_CONDITION_TAG,
        )
        mappings = self._persistence.mappings_pass(builder)
        if mappings is not None:
            builder.add_compiler_pass(mappings, priority=_PASS_PRIORITY)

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
        """Register what every firewall's second step is built over, and where it keeps factors.

        The controllers of the step's own routes are registered whatever is
        offered, and the routes loaded for ``setup()`` to hand the
        application's routes files. With the console bundle active, the
        commands of the factors offered join them — the one printing an
        app's current code in the ``dev`` environment alone.
        """
        register_shared_services(services, config)
        register_totp(services, config)
        register_backup_codes(services, config)
        register_trusted_devices(services, config)
        register_email(services, config, builder)
        self._persistence.register(config, services, builder)
        register_routes(services, config, builder)
        if bundle_active(builder, "console"):
            register_commands(services, config, builder)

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
                carries a forgery token nothing on the firewall checks; when
                the users' second factors are kept in a database and the orm
                bundle is not active; when a store the application named under
                ``persistence`` is not a registered service; when codes are
                sent by email with nothing to send them through, no storage to
                count them in, or beside a step counting no code submitted; or
                when a provider's tag names none, or two providers share a name;
                or when ``second_factor_methods`` leaves out the method a
                registered provider records.
        """
        refuse_unservable_firewalls(builder)
        self._persistence.refuse_what_nothing_can_serve(builder)
        refuse_what_email_cannot_serve(builder)
        settle_second_factor_methods(builder, offer_providers(builder))
        offer_conditions(builder)

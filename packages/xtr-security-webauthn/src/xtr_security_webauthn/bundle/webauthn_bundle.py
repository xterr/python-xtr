"""The xtr-security-webauthn bundle: passkeys on the security family.

Reads a :class:`WebauthnConfig` and registers the ceremonies, the stores, the
services behind the passkey routes and the routes themselves, the voters, and
the listener signing out a session whose passkey was removed — and, through the
security family's factory seam, the authenticator keyed ``webauthn``, so a
firewall signs users in with a passkey by listing a
:class:`~xtr_security_webauthn.bundle.WebauthnAuthenticatorConfig`.

It builds and boots with no configuration: no firewall asks for a passkey
until the application lists one, and a setting only the application can supply
— the relying party id, the secrets, where passkeys live — is checked where it
is used.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_dependency_injection import (
    Bundle,
    Definition,
    Origin,
    ServiceLocator,
    as_bundle,
    bundle_active,
    named_factory,
    required_bundle,
)
from xtr_event_dispatcher.bundle import LISTENER_TAG
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_http.authentication.factor_change_guard_interface import (
    FactorChangeGuardInterface,
)
from xtr_security_http.authentication.recency_factor_change_guard import (
    RecencyFactorChangeGuard,
)
from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent

from xtr_security_webauthn.authorization.voter.is_user_present_voter import IsUserPresentVoter
from xtr_security_webauthn.authorization.voter.is_user_verified_voter import IsUserVerifiedVoter
from xtr_security_webauthn.event_listener.passkey_token_refresh_listener import (
    PasskeyTokenRefreshListener,
)
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)

from ._ceremony_wiring import register_ceremonies
from ._command_wiring import register_commands
from ._enrollment_wiring import register_enrollment, register_options_storage
from ._persistence_wiring import PersistenceWiring
from ._refusals import refuse_unservable_firewalls
from .webauthn_config import WebauthnConfig

if TYPE_CHECKING:
    from xtr_dependency_injection import ContainerBuilder, ServiceConfigurator

__all__ = ["WebauthnBundle"]

#: Where the mappings pass runs: after every bundle's own ``process``, so a
#: database persistence with no orm bundle is reported by this bundle's refusal.
_PASS_PRIORITY: Final = -10100

_ORIGIN: Final = Origin("bundle", "webauthn")


@final
@required_bundle("xtr_security.bundle:SecurityBundle")
@required_bundle("xtr_clock.bundle:ClockBundle")
@required_bundle("xtr_event_dispatcher.bundle:EventDispatcherBundle")
@required_bundle("xtr_http_kernel.bundle:HttpKernelBundle")
# Harmless to activate: with it, a passkey's removal and a cached option's claim
# lock across processes, and the options counts too.
@required_bundle("xtr_lock.bundle:LockBundle", ignore_on_invalid=True)
@as_bundle("webauthn", config=WebauthnConfig)
class WebauthnBundle(Bundle[WebauthnConfig]):
    """Registers passkeys' shared services and opens the firewall key ``webauthn``.

    Requires the security, clock, event-dispatcher and HTTP-kernel bundles. The
    lock bundle comes along when its package is installed. The cache bundle is
    never brought along — it is probed where the cache options storage is
    chosen, so an application that merely installed its package is not forced
    to run a cache. The orm bundle is never brought along either — keeping
    passkeys in a database is the application's choice — so it is probed: a
    database persistence with it
    inactive is refused, naming the bundle and the package's ``orm`` extra.
    The second step's package is neither declared nor probed: the family's
    factor-change guard is how the two meet.
    """

    __slots__ = ("_persistence",)

    def __init__(self) -> None:
        """Hold the persistence wiring, which spans three of the hooks below."""
        self._persistence = PersistenceWiring()

    @override
    def build(self, builder: ContainerBuilder) -> None:
        """Add the pass loading the tables of a database persistence, with the orm bundle active."""
        mappings = self._persistence.mappings_pass(builder)
        if mappings is not None:
            builder.add_compiler_pass(mappings, priority=_PASS_PRIORITY)

    @override
    def prepend_extension(self, builder: ContainerBuilder) -> None:
        """Add the ``webauthn`` authenticator factory to security."""
        from xtr_security.bundle import (  # noqa: PLC0415 -- an active security bundle pulls this one in
            add_authenticator_factory,
        )

        from xtr_security_webauthn.factory.webauthn_authenticator_factory import (  # noqa: PLC0415 -- the factory reads this package's configuration, imported where it is used
            WebauthnAuthenticatorFactory,
        )

        builder.prepend_extension_config(
            "security", add_authenticator_factory(WebauthnAuthenticatorFactory())
        )

    @override
    def load_extension(
        self, config: WebauthnConfig, services: ServiceConfigurator, builder: ContainerBuilder
    ) -> None:
        """Register the stores, the ceremonies, the passkey services and routes, and listeners."""
        self._persistence.register(config, services, builder)
        register_options_storage(services, config, cache_active=bundle_active(builder, "cache"))
        register_ceremonies(services, config, builder)
        register_enrollment(services, config)
        # Voters by inheritance: the security bundle collects them with the others.
        _ = services.set(IsUserPresentVoter)
        _ = services.set(IsUserVerifiedVoter)
        # On the main dispatcher: the context listener announces the check
        # there, and it does not reach a firewall's own.
        _ = services.set(_passkey_token_refresh_listener).add_tag(
            LISTENER_TAG, event=CheckRefreshedUserEvent, priority=0
        )
        # Probed, never brought along: the commands need the console package.
        if bundle_active(builder, "console"):
            register_commands(services, builder)

    @override
    def process(self, builder: ContainerBuilder) -> None:
        """Refuse what nothing can serve, then fall back to the recency guard where none is.

        Raises:
            InvalidConfigurationError: When passkeys are kept in a database
                and the orm bundle is not active, a store the application named
                is not registered, pending options are kept where nothing can
                keep them, or options are counted with nothing to count in.
        """
        self._persistence.refuse_what_nothing_can_serve(builder)
        refuse_unservable_firewalls(builder)
        if not builder.has(FactorChangeGuardInterface):
            _ = builder.set_definition(
                Definition(
                    (FactorChangeGuardInterface, None),
                    named_factory(_recency_guard, "webauthn_recency_factor_change_guard"),
                    "factory",
                    "singleton",
                    _ORIGIN,
                )
            )


def _passkey_token_refresh_listener(
    credential_records: ServiceLocator[CredentialRecordRepositoryInterface],
) -> PasskeyTokenRefreshListener:
    """Build the listener signing out a session whose passkey was removed."""
    return PasskeyTokenRefreshListener(credential_records)


_passkey_token_refresh_listener.__annotations__ = {
    "credential_records": ServiceLocator[CredentialRecordRepositoryInterface],
    "return": PasskeyTokenRefreshListener,
}


def _recency_guard(
    trust_resolver: AuthenticationTrustResolverInterface,
) -> RecencyFactorChangeGuard:
    """Build the fallback guard: a recent sign-in may change the user's factors."""
    return RecencyFactorChangeGuard(trust_resolver)


_recency_guard.__annotations__ = {
    "trust_resolver": AuthenticationTrustResolverInterface,
    "return": FactorChangeGuardInterface,
}

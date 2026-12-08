"""Registering the services every firewall's second step is built over.

The firewalls' own services — the authenticator, its answers, the listeners
of each firewall — are the factory's, one set per firewall. What they are
built over is one set for the application, registered here: the providers and
the conditions, the initiator holding a first factor's token back, the factory
of the pending token and the decider of the provider asked for first, the
factory of a first factor's context, the voter granting a pending sign-in its
own paths, the trust resolver telling it from a finished sign-in, and the
listener keeping it signed in while its user is reloaded.

What a factor needs is registered with the factor, and only when it is
offered: the encrypter of an authenticator app's secret with the app.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from collections.abc import Mapping
from typing import TYPE_CHECKING, Annotated

from xtr_clock import ClockInterface
from xtr_dependency_injection import AutowireDecorated, ServiceLocator
from xtr_dependency_injection.config.env_placeholder import env_placeholders_in
from xtr_event_dispatcher.bundle import LISTENER_TAG
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent

from xtr_security_two_factor.authentication.token.two_factor_token_factory import (
    TwoFactorTokenFactory,
)
from xtr_security_two_factor.authentication.token.two_factor_token_factory_interface import (
    TwoFactorTokenFactoryInterface,
)
from xtr_security_two_factor.authentication.two_factor_authentication_trust_resolver import (
    TwoFactorAuthenticationTrustResolver,
)
from xtr_security_two_factor.authentication_context_factory import AuthenticationContextFactory
from xtr_security_two_factor.authentication_context_factory_interface import (
    AuthenticationContextFactoryInterface,
)
from xtr_security_two_factor.authorization.voter.two_factor_in_progress_voter import (
    TwoFactorInProgressVoter,
)
from xtr_security_two_factor.condition.authenticated_token_condition import (
    AuthenticatedTokenCondition,
)
from xtr_security_two_factor.condition.ip_whitelist_condition import IpWhitelistCondition
from xtr_security_two_factor.condition.multi_factor_proof_condition import (
    MultiFactorProofCondition,
)
from xtr_security_two_factor.condition.trusted_device_condition import TrustedDeviceCondition
from xtr_security_two_factor.condition.two_factor_condition_interface import (
    TwoFactorConditionInterface,
)
from xtr_security_two_factor.condition.two_factor_condition_registry import (
    TwoFactorConditionRegistry,
)
from xtr_security_two_factor.event_listener.pending_token_refresh_listener import (
    PRIORITY as PENDING_TOKEN_REFRESH_PRIORITY,
)
from xtr_security_two_factor.event_listener.pending_token_refresh_listener import (
    PendingTokenRefreshListener,
)
from xtr_security_two_factor.ip_whitelist._entries import refuse_unreadable_entries
from xtr_security_two_factor.ip_whitelist.default_ip_whitelist_provider import (
    DefaultIpWhitelistProvider,
)
from xtr_security_two_factor.ip_whitelist.ip_whitelist_provider_interface import (
    IpWhitelistProviderInterface,
)
from xtr_security_two_factor.provider.two_factor_provider_decider import TwoFactorProviderDecider
from xtr_security_two_factor.provider.two_factor_provider_decider_interface import (
    TwoFactorProviderDeciderInterface,
)
from xtr_security_two_factor.provider.two_factor_provider_initiator import (
    TwoFactorProviderInitiator,
)
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)
from xtr_security_two_factor.trusted_device._lazy_trusted_device_manager import (
    trusted_device_manager_on_first_use,
)
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

from ._tagged_services import TWO_FACTOR_CONDITION_TAG, provider_qualifier

if TYPE_CHECKING:
    from collections.abc import Awaitable, Callable

    from xtr_dependency_injection import ServiceConfigurator

    from .two_factor_config import TwoFactorConfig

__all__ = ["register_shared_services"]


def register_shared_services(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Register what every firewall's second step is built over, as ``config`` describes it."""
    _ = services.set(_provider_registry).set_argument("provider_methods", {})
    _register_conditions(services, config)
    _register_initiator(services, config)
    _ = services.set(AuthenticationContextFactory)
    services.alias(AuthenticationContextFactoryInterface, AuthenticationContextFactory)
    # A voter by inheritance: the security bundle collects it with the others.
    _ = services.set(TwoFactorInProgressVoter)
    # Aimed at the class the security bundle registers the resolver under: the
    # interface its readers ask for is an alias, which a decoration's target is
    # looked up without following — the decoration of the class is what the
    # interface resolves to. The methods a second factor is proven by are
    # written once every provider is registered.
    trust_resolver = services.set(_trust_resolver(config))
    _ = trust_resolver.set_decorated_service(AuthenticationTrustResolver)
    _ = trust_resolver.set_argument("second_factor_methods", ())
    # On the main dispatcher: the context listener announces the check there,
    # and it does not reach a firewall's own.
    _ = services.set(PendingTokenRefreshListener).add_tag(
        LISTENER_TAG,
        event=CheckRefreshedUserEvent,
        priority=PENDING_TOKEN_REFRESH_PRIORITY,
    )


async def _provider_registry(
    providers: ServiceLocator[TwoFactorProviderInterface],
    provider_methods: Mapping[str, str],
) -> TwoFactorProviderRegistry:
    """Build the registry over every provider offered to it, in the order they were offered.

    Args:
        providers: The providers, each under the qualifier its name gives it;
            built only when the registry is.
        provider_methods: The method each provider's tag declares, by its
            name, in order — written by the bundle once every provider is
            registered.
    """
    return TwoFactorProviderRegistry(
        {name: await providers.get(provider_qualifier(name)) for name in provider_methods},
        declared_methods=provider_methods,
    )


_provider_registry.__annotations__ = {
    "providers": ServiceLocator[TwoFactorProviderInterface],
    "provider_methods": Mapping[str, str],
    "return": TwoFactorProviderRegistry,
}


def _register_conditions(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Register the condition registry, its allow list, and the application's own condition.

    The allow list's entries are read as the build has them, every parameter
    reference resolved: one that names no network stops the build. An entry
    read from the environment is checked as the provider is built, once the
    container has read the variable.

    Raises:
        InvalidConfigurationError: When an entry of ``ip_whitelist`` names no
            address and no network, or several of them.
    """
    own_provider = config.ip_whitelist_provider
    if own_provider is None:
        refuse_unreadable_entries(
            entry for entry in config.ip_whitelist if not env_placeholders_in(entry)
        )
        _ = services.set(_default_ip_whitelist_provider(config.ip_whitelist))
        services.alias(IpWhitelistProviderInterface, DefaultIpWhitelistProvider)
    else:
        _ = services.set(own_provider)
        services.alias(IpWhitelistProviderInterface, own_provider)
    own_condition = config.two_factor_condition
    if own_condition is not None:
        # Tagged here, not left to the autoconfiguration: a class shaped like a
        # condition need not derive from the interface to be one.
        _ = services.set(own_condition).add_tag(TWO_FACTOR_CONDITION_TAG)
    _ = services.set(_condition_registry(config)).set_argument("condition_qualifiers", ())


def _default_ip_whitelist_provider(
    ip_whitelist: tuple[str, ...],
) -> Callable[[], DefaultIpWhitelistProvider]:
    """Return the factory of the provider supplying the configured allow list."""

    def default_ip_whitelist_provider() -> DefaultIpWhitelistProvider:
        return DefaultIpWhitelistProvider(ip_whitelist)

    default_ip_whitelist_provider.__annotations__ = {"return": DefaultIpWhitelistProvider}
    return default_ip_whitelist_provider


def _condition_registry(
    config: TwoFactorConfig,
) -> Callable[..., Awaitable[TwoFactorConditionRegistry]]:
    """Return the factory of the registry asking the conditions in order.

    The built-in ones come first, the cheapest first — the kind of token the
    first factor created, the address it came from, a first factor that proved
    several, and, where users may trust a browser, the browser it came from —
    and the application's own after them, in the order they were registered.
    The browser's condition reaches the manager through a locator, the first
    time it weighs one: a sign-in an earlier condition settled never builds it.
    """
    security_tokens = config.security_tokens
    trusted_device = config.trusted_device

    async def two_factor_condition_registry(
        ip_whitelist_provider: IpWhitelistProviderInterface,
        event_dispatcher: EventDispatcherInterface,
        conditions: ServiceLocator[TwoFactorConditionInterface],
        condition_qualifiers: tuple[str, ...],
        trusted_device_managers: ServiceLocator[TrustedDeviceManagerInterface] | None = None,
    ) -> TwoFactorConditionRegistry:
        own = [await conditions.get(qualifier) for qualifier in condition_qualifiers]
        trusted = (
            []
            if trusted_device_managers is None
            else [
                TrustedDeviceCondition(
                    trusted_device_manager_on_first_use(trusted_device_managers),
                    honored_on_re_authentication=trusted_device.honored_on_re_authentication,
                ),
            ]
        )
        return TwoFactorConditionRegistry(
            [
                AuthenticatedTokenCondition(security_tokens),
                IpWhitelistCondition(ip_whitelist_provider),
                MultiFactorProofCondition(),
                *trusted,
                *own,
            ],
            event_dispatcher,
        )

    annotations: dict[str, object] = {
        "ip_whitelist_provider": IpWhitelistProviderInterface,
        "event_dispatcher": EventDispatcherInterface,
        "conditions": ServiceLocator[TwoFactorConditionInterface],
        "condition_qualifiers": tuple[str, ...],
        "return": TwoFactorConditionRegistry,
    }
    # Named only when users may trust a browser, and never as an optional: the
    # container leaves a parameter annotated ``T | None`` to its default.
    if trusted_device.enabled:
        annotations["trusted_device_managers"] = ServiceLocator[TrustedDeviceManagerInterface]
    two_factor_condition_registry.__annotations__ = annotations
    return two_factor_condition_registry


def _register_initiator(services: ServiceConfigurator, config: TwoFactorConfig) -> None:
    """Register the initiator, over the token factory and the decider ``config`` names."""
    own_token_factory = config.two_factor_token_factory
    if own_token_factory is None:
        _ = services.set(_two_factor_token_factory)
        services.alias(TwoFactorTokenFactoryInterface, TwoFactorTokenFactory)
    else:
        _ = services.set(own_token_factory)
        services.alias(TwoFactorTokenFactoryInterface, own_token_factory)
    decider = config.two_factor_provider_decider
    decider = TwoFactorProviderDecider if decider is None else decider
    _ = services.set(decider)
    services.alias(TwoFactorProviderDeciderInterface, decider)
    _ = services.set(_provider_initiator)


def _two_factor_token_factory(clock: ClockInterface) -> TwoFactorTokenFactory:
    """Build the factory of the pending token, reading the start of a step off the clock."""
    return TwoFactorTokenFactory(clock)


_two_factor_token_factory.__annotations__ = {
    "clock": ClockInterface,
    "return": TwoFactorTokenFactory,
}


def _provider_initiator(
    provider_registry: TwoFactorProviderRegistry,
    two_factor_token_factory: TwoFactorTokenFactoryInterface,
    two_factor_provider_decider: TwoFactorProviderDeciderInterface,
) -> TwoFactorProviderInitiator:
    """Build the initiator over the providers, the token factory and the decider."""
    return TwoFactorProviderInitiator(
        provider_registry,
        two_factor_token_factory,
        two_factor_provider_decider,
    )


_provider_initiator.__annotations__ = {
    "provider_registry": TwoFactorProviderRegistry,
    "two_factor_token_factory": TwoFactorTokenFactoryInterface,
    "two_factor_provider_decider": TwoFactorProviderDeciderInterface,
    "return": TwoFactorProviderInitiator,
}


def _trust_resolver(
    config: TwoFactorConfig,
) -> Callable[..., TwoFactorAuthenticationTrustResolver]:
    """Return the factory of the decoration of the security bundle's trust resolver."""
    recency_requires_second_factor = config.recency_requires_second_factor

    def two_factor_authentication_trust_resolver(
        authentication_trust_resolver: AuthenticationTrustResolver,
        second_factor_methods: tuple[str, ...],
    ) -> TwoFactorAuthenticationTrustResolver:
        return TwoFactorAuthenticationTrustResolver(
            authentication_trust_resolver,
            recency_requires_second_factor=recency_requires_second_factor,
            second_factor_methods=second_factor_methods,
        )

    two_factor_authentication_trust_resolver.__annotations__ = {
        "authentication_trust_resolver": Annotated[
            AuthenticationTrustResolver,
            AutowireDecorated(),
        ],
        "second_factor_methods": tuple[str, ...],
        "return": TwoFactorAuthenticationTrustResolver,
    }
    return two_factor_authentication_trust_resolver

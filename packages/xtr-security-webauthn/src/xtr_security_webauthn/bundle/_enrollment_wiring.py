"""Registering what a signed-in user's passkeys are registered and managed through.

The users' entities, where pending options wait, the services behind the
passkey routes, the guard every route checks a request through, the
controllers and the page marker's reader — each route's controller built per
request, reaching the services through locators, so a firewall without
passkeys answers ``404`` whatever the stores would refuse — and the routes
themselves, loaded for ``setup()`` to hand the application's routes files.

Every factory here states its annotations as objects: the container reads them
to fill each parameter.
"""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_cache_contracts import CacheItemPoolInterface
from xtr_clock import ClockInterface
from xtr_dependency_injection import ServiceLocator, named_factory
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_lock import LockFactory
from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_core.authentication.token.storage.token_storage_interface import (
    TokenStorageInterface,
)
from xtr_security_http.authentication.factor_change_guard_interface import (
    FactorChangeGuardInterface,
)
from xtr_security_http.firewall_map_interface import FirewallMapInterface

from xtr_security_webauthn._options_limiter import OptionsLimiter
from xtr_security_webauthn._webauthn_firewall import WebauthnFirewall
from xtr_security_webauthn.aaguid_name_provider_interface import AaguidNameProviderInterface
from xtr_security_webauthn.alternative_sign_in_checker_interface import (
    AlternativeSignInCheckerInterface,
)
from xtr_security_webauthn.authenticator_attestation_response_validator import (
    AuthenticatorAttestationResponseValidator,
)
from xtr_security_webauthn.controller._passkey_guard import PasskeyGuard
from xtr_security_webauthn.controller._passkey_page import PasskeyPage
from xtr_security_webauthn.controller.passkey_controller import PasskeyController
from xtr_security_webauthn.controller.passkey_registration_controller import (
    PasskeyRegistrationController,
)
from xtr_security_webauthn.current_user_entity_guesser import CurrentUserEntityGuesser
from xtr_security_webauthn.enrollment.passkey_inventory import PasskeyInventory
from xtr_security_webauthn.enrollment.passkey_registration import PasskeyRegistration
from xtr_security_webauthn.options.public_key_credential_creation_options_factory import (
    PublicKeyCredentialCreationOptionsFactory,
)
from xtr_security_webauthn.options_storage.cache_options_storage import CacheOptionsStorage
from xtr_security_webauthn.options_storage.options_storage_interface import (
    OptionsStorageInterface,
)
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage
from xtr_security_webauthn.password_alternative_sign_in_checker import (
    PasswordAlternativeSignInChecker,
)
from xtr_security_webauthn.repository.credential_record_repository_interface import (
    CredentialRecordRepositoryInterface,
)
from xtr_security_webauthn.repository.public_key_credential_user_entity_repository_interface import (  # noqa: E501 -- a module path cannot wrap
    PublicKeyCredentialUserEntityRepositoryInterface,
)
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator
from xtr_security_webauthn.user_entity_generator_interface import UserEntityGeneratorInterface
from xtr_security_webauthn.user_entity_guesser_interface import UserEntityGuesserInterface

from ._ceremony_wiring import required_rp_id
from .options_storage_configs import CacheOptionsStorageConfig

if TYPE_CHECKING:
    from collections.abc import Callable

    from xtr_dependency_injection import ServiceConfigurator

    from .webauthn_config import WebauthnConfig

__all__ = ["register_enrollment", "register_options_storage"]


def register_options_storage(
    services: ServiceConfigurator, config: WebauthnConfig, *, cache_active: bool
) -> None:
    """Register where pending options wait: the session, or — with its bundle — a cache pool."""
    storage = config.options_storage
    if not isinstance(storage, CacheOptionsStorageConfig):
        _ = services.set(_session_options_storage)
        services.alias(OptionsStorageInterface, SessionOptionsStorage)
        return
    if not cache_active:
        return
    lock_ttl = storage.lock_ttl

    def webauthn_cache_options_storage(
        cache_item_pool: CacheItemPoolInterface, lock_factory: LockFactory, clock: ClockInterface
    ) -> CacheOptionsStorage:
        return CacheOptionsStorage(cache_item_pool, lock_factory, lock_ttl=lock_ttl, clock=clock)

    webauthn_cache_options_storage.__annotations__ = {
        "cache_item_pool": CacheItemPoolInterface,
        "lock_factory": LockFactory,
        "clock": ClockInterface,
        "return": CacheOptionsStorage,
    }
    _ = services.set(
        named_factory(webauthn_cache_options_storage, "webauthn_cache_options_storage")
    )
    services.alias(OptionsStorageInterface, CacheOptionsStorage)


def _session_options_storage(clock: ClockInterface) -> SessionOptionsStorage:
    """Keep pending options in the request's session, ending them on the application's clock."""
    return SessionOptionsStorage(clock)


_session_options_storage.__annotations__ = {
    "clock": ClockInterface,
    "return": SessionOptionsStorage,
}


def register_enrollment(services: ServiceConfigurator, config: WebauthnConfig) -> None:
    """Register the users' entities, the passkey services, the guard, controllers and routes."""
    user_entity_class = config.user_entity.classname

    def webauthn_user_entity_generator(clock: ClockInterface) -> UserEntityGenerator:
        return UserEntityGenerator(user_entity_class, clock)

    webauthn_user_entity_generator.__annotations__ = {
        "clock": ClockInterface,
        "return": UserEntityGenerator,
    }
    _ = services.set(
        named_factory(webauthn_user_entity_generator, "webauthn_user_entity_generator")
    )
    services.alias(UserEntityGeneratorInterface, UserEntityGenerator)
    _ = services.set(_user_entity_guesser)
    services.alias(UserEntityGuesserInterface, CurrentUserEntityGuesser)
    checker = config.alternative_sign_in_checker or PasswordAlternativeSignInChecker
    _ = services.set(checker)
    services.alias(AlternativeSignInCheckerInterface, checker)
    if config.aaguid_name_provider is not None:
        _ = services.set(config.aaguid_name_provider)
        services.alias(AaguidNameProviderInterface, config.aaguid_name_provider)
    _ = services.set(_passkey_registration(config))
    _ = services.set(_passkey_inventory(config)).set_argument("rp_id", config.rp_id)
    for scoped in (_passkey_guard, _registration_controller, _passkey_controller, _passkey_page):
        _ = services.set(scoped, lifetime="scoped")
    # The route resource: scanned so the http kernel carries it to setup(),
    # which hands it to the application's routes files.
    services.load("xtr_security_webauthn.routing")


def _user_entity_guesser(
    user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
    user_entity_generator: UserEntityGeneratorInterface,
) -> CurrentUserEntityGuesser:
    """Build what finds a signed-in user's entity, or makes one."""
    return CurrentUserEntityGuesser(user_entity_repository, user_entity_generator)


_user_entity_guesser.__annotations__ = {
    "user_entity_repository": PublicKeyCredentialUserEntityRepositoryInterface,
    "user_entity_generator": UserEntityGeneratorInterface,
    "return": CurrentUserEntityGuesser,
}


def _passkey_registration(config: WebauthnConfig) -> Callable[..., PasskeyRegistration]:
    user_entity_class = config.user_entity.classname

    def webauthn_passkey_registration(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        creation_options_factory: PublicKeyCredentialCreationOptionsFactory,
        options_storage: OptionsStorageInterface,
        user_entity_guesser: UserEntityGuesserInterface,
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credential_record_repository: CredentialRecordRepositoryInterface,
        attestation_validator: AuthenticatorAttestationResponseValidator,
        event_dispatcher: EventDispatcherInterface,
        clock: ClockInterface,
    ) -> PasskeyRegistration:
        return PasskeyRegistration(
            creation_options_factory,
            options_storage,
            user_entity_guesser,
            user_entity_repository,
            credential_record_repository,
            attestation_validator,
            event_dispatcher,
            user_entity_class=user_entity_class,
            clock=clock,
        )

    webauthn_passkey_registration.__annotations__ = {
        "creation_options_factory": PublicKeyCredentialCreationOptionsFactory,
        "options_storage": OptionsStorageInterface,
        "user_entity_guesser": UserEntityGuesserInterface,
        "user_entity_repository": PublicKeyCredentialUserEntityRepositoryInterface,
        "credential_record_repository": CredentialRecordRepositoryInterface,
        "attestation_validator": AuthenticatorAttestationResponseValidator,
        "event_dispatcher": EventDispatcherInterface,
        "clock": ClockInterface,
        "return": PasskeyRegistration,
    }
    return named_factory(webauthn_passkey_registration, "webauthn_passkey_registration")


def _passkey_inventory(config: WebauthnConfig) -> Callable[..., PasskeyInventory]:
    def webauthn_passkey_inventory(  # noqa: PLR0913, PLR0917 -- one parameter per service the container hands over
        user_entity_repository: PublicKeyCredentialUserEntityRepositoryInterface,
        credential_record_repository: CredentialRecordRepositoryInterface,
        user_entity_guesser: UserEntityGuesserInterface,
        alternative_sign_in_checker: AlternativeSignInCheckerInterface,
        lock_factory: LockFactory,
        event_dispatcher: EventDispatcherInterface,
        rp_id: str,
        aaguid_name_provider: AaguidNameProviderInterface | None = None,
    ) -> PasskeyInventory:
        return PasskeyInventory(
            user_entity_repository,
            credential_record_repository,
            user_entity_guesser,
            alternative_sign_in_checker,
            lock_factory,
            event_dispatcher,
            rp_id=required_rp_id(rp_id),
            aaguid_name_provider=aaguid_name_provider,
        )

    annotations: dict[str, object] = {
        "user_entity_repository": PublicKeyCredentialUserEntityRepositoryInterface,
        "credential_record_repository": CredentialRecordRepositoryInterface,
        "user_entity_guesser": UserEntityGuesserInterface,
        "alternative_sign_in_checker": AlternativeSignInCheckerInterface,
        "lock_factory": LockFactory,
        "event_dispatcher": EventDispatcherInterface,
        "rp_id": str,
        "return": PasskeyInventory,
    }
    # Named only when configured, and never as an optional: the container
    # leaves a parameter annotated ``T | None`` to its default.
    if config.aaguid_name_provider is not None:
        annotations["aaguid_name_provider"] = AaguidNameProviderInterface
    webauthn_passkey_inventory.__annotations__ = annotations
    return named_factory(webauthn_passkey_inventory, "webauthn_passkey_inventory")


def _passkey_guard(
    token_storage: TokenStorageInterface,
    firewall_map: FirewallMapInterface,
    firewalls: ServiceLocator[WebauthnFirewall],
    trust_resolver: AuthenticationTrustResolverInterface,
    factor_change_guard: FactorChangeGuardInterface,
) -> PasskeyGuard:
    """Build the guard every passkey route checks a request through, over the request's token."""
    return PasskeyGuard(token_storage, firewall_map, firewalls, trust_resolver, factor_change_guard)


_passkey_guard.__annotations__ = {
    "token_storage": TokenStorageInterface,
    "firewall_map": FirewallMapInterface,
    "firewalls": ServiceLocator[WebauthnFirewall],
    "trust_resolver": AuthenticationTrustResolverInterface,
    "factor_change_guard": FactorChangeGuardInterface,
    "return": PasskeyGuard,
}


def _registration_controller(
    guard: PasskeyGuard,
    registrations: ServiceLocator[PasskeyRegistration],
    inventories: ServiceLocator[PasskeyInventory],
    options_limiters: ServiceLocator[OptionsLimiter],
    event_dispatcher: EventDispatcherInterface,
) -> PasskeyRegistrationController:
    """Build the controller registering a passkey."""
    return PasskeyRegistrationController(
        guard, registrations, inventories, options_limiters, event_dispatcher
    )


_registration_controller.__annotations__ = {
    "guard": PasskeyGuard,
    "registrations": ServiceLocator[PasskeyRegistration],
    "inventories": ServiceLocator[PasskeyInventory],
    "options_limiters": ServiceLocator[OptionsLimiter],
    "event_dispatcher": EventDispatcherInterface,
    "return": PasskeyRegistrationController,
}


def _passkey_controller(
    guard: PasskeyGuard,
    inventories: ServiceLocator[PasskeyInventory],
    event_dispatcher: EventDispatcherInterface,
) -> PasskeyController:
    """Build the controller listing, renaming and removing passkeys."""
    return PasskeyController(guard, inventories, event_dispatcher)


_passkey_controller.__annotations__ = {
    "guard": PasskeyGuard,
    "inventories": ServiceLocator[PasskeyInventory],
    "event_dispatcher": EventDispatcherInterface,
    "return": PasskeyController,
}


def _passkey_page(
    guard: PasskeyGuard, inventories: ServiceLocator[PasskeyInventory]
) -> PasskeyPage:
    """Build what the page marker reads a passkey page through."""
    return PasskeyPage(guard, inventories)


_passkey_page.__annotations__ = {
    "guard": PasskeyGuard,
    "inventories": ServiceLocator[PasskeyInventory],
    "return": PasskeyPage,
}

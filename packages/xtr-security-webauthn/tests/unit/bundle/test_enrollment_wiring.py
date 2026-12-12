"""Registering where pending options wait, and what passkeys are registered and managed through."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_event_dispatcher_contracts import EventDispatcherInterface

from tests.support.app_models import AppUserEntity
from tests.support.wiring import RecordingConfigurator
from xtr_security_webauthn.aaguid_name_provider_interface import AaguidNameProviderInterface
from xtr_security_webauthn.alternative_sign_in_checker_interface import (
    AlternativeSignInCheckerInterface,
)
from xtr_security_webauthn.bundle import (
    CacheOptionsStorageConfig,
    UserEntityConfig,
    WebauthnConfig,
)
from xtr_security_webauthn.bundle._enrollment_wiring import (
    register_enrollment,
    register_options_storage,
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
from xtr_security_webauthn.exception import InvalidConfigurationError
from xtr_security_webauthn.options_storage.cache_options_storage import CacheOptionsStorage
from xtr_security_webauthn.options_storage.options_storage_interface import (
    OptionsStorageInterface,
)
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage
from xtr_security_webauthn.password_alternative_sign_in_checker import (
    PasswordAlternativeSignInChecker,
)
from xtr_security_webauthn.user_entity_generator import UserEntityGenerator
from xtr_security_webauthn.user_entity_generator_interface import UserEntityGeneratorInterface
from xtr_security_webauthn.user_entity_guesser_interface import UserEntityGuesserInterface

if TYPE_CHECKING:
    from uuid import UUID

    from xtr_security_core.user.user_interface import UserInterface

_PER_REQUEST = (PasskeyGuard, PasskeyRegistrationController, PasskeyController, PasskeyPage)


@final
class _Checker(AlternativeSignInCheckerInterface):
    """The application's own word on who signs in without passkeys."""

    @override
    async def can_sign_in_without_passkeys(self, user: UserInterface, realm: str) -> bool:
        del user, realm
        return True


@final
class _Names(AaguidNameProviderInterface):
    """The application's own names of authenticator models."""

    @override
    async def name_of(self, aaguid: UUID) -> str | None:
        del aaguid
        return None


def _enrolled(config: WebauthnConfig) -> RecordingConfigurator:
    configurator = RecordingConfigurator()
    register_enrollment(configurator.as_configurator(), config)
    return configurator


def test_pending_options_wait_in_the_session_unless_told_otherwise() -> None:
    configurator = RecordingConfigurator()

    register_options_storage(configurator.as_configurator(), WebauthnConfig(), cache_active=True)

    assert configurator.types() == [SessionOptionsStorage]
    assert configurator.aliases == {(OptionsStorageInterface, None): (SessionOptionsStorage, None)}


def test_pending_options_wait_in_the_cache_pool_with_its_bundle_active() -> None:
    configurator = RecordingConfigurator()
    config = WebauthnConfig(options_storage=CacheOptionsStorageConfig(lock_ttl=5.0))

    register_options_storage(configurator.as_configurator(), config, cache_active=True)

    built = configurator.registered(CacheOptionsStorage).provider(object(), object(), MockClock())
    assert configurator.aliases == {(OptionsStorageInterface, None): (CacheOptionsStorage, None)}
    assert isinstance(built, CacheOptionsStorage)
    assert built._lock_ttl == 5.0


def test_a_cache_pool_with_no_cache_bundle_is_left_for_the_refusal_to_name() -> None:
    configurator = RecordingConfigurator()
    config = WebauthnConfig(options_storage=CacheOptionsStorageConfig())

    register_options_storage(configurator.as_configurator(), config, cache_active=False)

    assert (configurator.definitions, configurator.aliases) == ([], {})


def test_the_services_behind_the_routes_are_registered_and_the_routes_loaded() -> None:
    configurator = _enrolled(WebauthnConfig(rp_id="example.com"))

    assert configurator.loaded == ["xtr_security_webauthn.routing"]
    assert {
        (UserEntityGeneratorInterface, None): (UserEntityGenerator, None),
        (UserEntityGuesserInterface, None): (CurrentUserEntityGuesser, None),
        (AlternativeSignInCheckerInterface, None): (PasswordAlternativeSignInChecker, None),
    }.items() <= configurator.aliases.items()
    assert (AaguidNameProviderInterface, None) not in configurator.aliases
    inventory = configurator.registered(PasskeyInventory)
    assert inventory.arguments == {"rp_id": "example.com"}
    assert "aaguid_name_provider" not in inventory.parameters


@pytest.mark.parametrize("service_type", _PER_REQUEST)
def test_the_guard_controllers_and_page_reader_are_built_per_request(service_type: type) -> None:
    definition = _enrolled(WebauthnConfig()).registered(service_type)

    built = definition.provider(*(object() for _ in definition.parameters))

    assert definition.lifetime == "scoped"
    assert isinstance(built, service_type)


def test_a_checker_and_a_name_provider_the_application_names_are_used() -> None:
    config = WebauthnConfig(alternative_sign_in_checker=_Checker, aaguid_name_provider=_Names)

    configurator = _enrolled(config)

    assert configurator.aliases[(AlternativeSignInCheckerInterface, None)] == (_Checker, None)
    assert configurator.aliases[(AaguidNameProviderInterface, None)] == (_Names, None)
    parameters = configurator.registered(PasskeyInventory).parameters
    assert parameters["aaguid_name_provider"] is AaguidNameProviderInterface


@pytest.mark.parametrize("service_type", [PasskeyRegistration, PasskeyInventory])
def test_the_services_storing_a_change_are_handed_the_main_dispatcher(service_type: type) -> None:
    definition = _enrolled(WebauthnConfig()).registered(service_type)

    assert definition.parameters["event_dispatcher"] is EventDispatcherInterface


def test_the_services_built_announce_on_the_dispatcher_handed_over() -> None:
    configurator = _enrolled(WebauthnConfig())
    dispatcher = EventDispatcher()

    registration = configurator.registered(PasskeyRegistration).provider(
        *(object() for _ in range(6)), dispatcher, MockClock()
    )
    inventory = configurator.registered(PasskeyInventory).provider(
        *(object() for _ in range(5)), dispatcher, "example.com"
    )

    assert isinstance(registration, PasskeyRegistration)
    assert isinstance(inventory, PasskeyInventory)
    assert registration._event_dispatcher is inventory._event_dispatcher is dispatcher


def test_the_inventory_built_refuses_a_relying_party_never_configured() -> None:
    definition = _enrolled(WebauthnConfig()).registered(PasskeyInventory)
    handed = [object() for _ in range(6)]

    built = definition.provider(*handed, "example.com")

    assert isinstance(built, PasskeyInventory)
    assert built._rp_id == "example.com"
    with pytest.raises(InvalidConfigurationError, match="rp_id"):
        _ = definition.provider(*handed, "")


def test_users_are_made_and_stored_as_the_class_the_application_configured() -> None:
    config = WebauthnConfig(user_entity=UserEntityConfig(classname=AppUserEntity))
    configurator = _enrolled(config)

    generator = configurator.registered(UserEntityGenerator).provider(MockClock())
    registration = configurator.registered(PasskeyRegistration).provider(
        *(object() for _ in range(7)), MockClock()
    )

    assert isinstance(generator, UserEntityGenerator)
    assert generator._user_entity_class is AppUserEntity
    assert isinstance(registration, PasskeyRegistration)
    assert registration._user_entity_class is AppUserEntity

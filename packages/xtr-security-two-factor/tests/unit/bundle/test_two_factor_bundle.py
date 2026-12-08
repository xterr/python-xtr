"""The bundle: the peers it brings, the factory it opens, and what its hooks register.

The fixture's application declares providers on their classes and registers a
condition of its own; the environments it is built in name more of the
application's own classes in the bundle's settings.
"""

from __future__ import annotations

from typing import Final, cast

import pytest
from xtr_dependency_injection import Kernel, unit_of_work
from xtr_dependency_injection.testing import assert_zero_config
from xtr_event_dispatcher import EventDispatcher, LazyListener
from xtr_event_dispatcher_contracts import EventDispatcherInterface
from xtr_security.bundle import SecurityConfig
from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent
from xtr_translation import TranslatorBagInterface
from xtr_translation.bundle import TranslationBundle
from xtr_translation_contracts import TranslatorInterface

from tests.fixtures.bundle_settings.config import TRANSLATED_ENV
from tests.fixtures.bundle_settings.services import EmailProvider, SkipsHenry, SmsProvider
from xtr_security_two_factor import (
    PendingTokenRefreshListener,
    TwoFactorConditionRegistry,
    TwoFactorProviderRegistry,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.event_listener.pending_token_refresh_listener import (
    PRIORITY as REFRESH_PRIORITY,
)
from xtr_security_two_factor.exception import (
    ExpiredTwoFactorAuthenticationError,
    InvalidTwoFactorCodeError,
    ReusedTwoFactorCodeError,
    TwoFactorError,
    TwoFactorProviderNotFoundError,
)

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.bundle_settings"

#: The public texts of the errors a user meets while a code is checked.
_MESSAGE_KEYS: Final = (
    InvalidTwoFactorCodeError.MESSAGE_KEY,
    ReusedTwoFactorCodeError.MESSAGE_KEY,
    ExpiredTwoFactorAuthenticationError.MESSAGE_KEY,
    TwoFactorProviderNotFoundError.MESSAGE_KEY,
)


def _kernel(env: str = "test") -> Kernel:
    """Return a kernel of the fixture's application, built in ``env``."""
    return Kernel(_FIXTURE, env=env, debug=True, bundles={TwoFactorBundle: {"all": True}})


async def _resolved[T](service: type[T]) -> T:
    """Return ``service`` as the fixture's application builds it."""
    async with await _kernel().boot() as booted:
        return await booted.container.get(service)


async def test_the_bundle_builds_and_boots_with_no_configuration() -> None:
    await assert_zero_config(TwoFactorBundle)


async def test_listing_the_bundle_alone_brings_its_peers_along() -> None:
    kernel = Kernel(
        TwoFactorBundle.__module__,
        env="test",
        bundles={TwoFactorBundle: {"all": True}},
        resources=(),
    )

    async with await kernel.boot() as booted:
        active = set(booted.kernel.bundles)

    assert {"security", "clock", "event_dispatcher", "http_kernel", "lock"} <= active


async def test_the_bundle_opens_the_firewall_key_two_factor() -> None:
    security = await _resolved(SecurityConfig)

    keys = [factory.key for factory in security.authenticator_factories]
    assert keys.count("two_factor") == 1


async def test_a_declared_provider_is_registered_under_the_name_it_was_declared_under() -> None:
    registry = await _resolved(TwoFactorProviderRegistry)

    assert isinstance(registry.get_provider("sms"), SmsProvider)


async def test_a_class_declared_under_two_names_is_one_provider_answering_to_both() -> None:
    registry = await _resolved(TwoFactorProviderRegistry)

    assert isinstance(registry.get_provider("email"), EmailProvider)
    assert registry.get_provider("email") is registry.get_provider("mail")


async def test_a_subclass_of_a_declared_provider_is_no_provider_of_its_own() -> None:
    registry = await _resolved(TwoFactorProviderRegistry)

    assert sorted(registry.get_all_providers()) == ["email", "mail", "sms"]


async def test_the_providers_are_offered_in_the_order_they_were_declared() -> None:
    registry = await _resolved(TwoFactorProviderRegistry)

    assert list(registry.get_all_providers()) == ["sms", "email", "mail"]


async def test_a_condition_registered_by_the_application_is_asked_by_the_registry() -> None:
    async with await _kernel().boot() as booted:
        registry = await booted.container.get(TwoFactorConditionRegistry)
        condition = await booted.container.get(SkipsHenry)

    assert condition in registry._conditions


async def test_a_pending_sign_in_is_weighed_again_on_the_main_dispatcher() -> None:
    async with await _kernel().boot() as booted, unit_of_work(booted.container) as unit:
        dispatcher = cast("EventDispatcher", await unit.get(EventDispatcherInterface))
        listed: list[tuple[type, int | None]] = []
        for listener in dispatcher.get_listeners(CheckRefreshedUserEvent):
            built = await listener.resolve() if isinstance(listener, LazyListener) else listener
            owner = cast("object", getattr(built, "__self__", built))
            priority = dispatcher.get_listener_priority(CheckRefreshedUserEvent, listener)
            listed.append((type(owner), priority))

    assert (PendingTokenRefreshListener, REFRESH_PRIORITY) in listed


async def test_the_steps_messages_are_read_from_its_catalogue_when_translation_is_active() -> None:
    kernel = Kernel(
        _FIXTURE,
        env=TRANSLATED_ENV,
        debug=True,
        bundles={TwoFactorBundle: {"all": True}, TranslationBundle: {"all": True}},
    )

    async with await kernel.boot() as booted:
        translator = await booted.container.get(TranslatorInterface)

    assert isinstance(translator, TranslatorBagInterface)
    catalogue = translator.get_catalogue("en")
    assert all(catalogue.defines(key, TwoFactorError.TRANSLATION_DOMAIN) for key in _MESSAGE_KEYS)

"""Preparing, once the response is decided, the provider a pending sign-in was asked to prepare."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from starlette.datastructures import MutableHeaders
from xtr_event_dispatcher.decorator import EventListenerDeclaration, listeners_declared_on
from xtr_http_kernel import ResponseEvent
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.providers import FakeProvider
from tests.support.sign_in import a_first_factor_token, a_request
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.provider._preparation_asks import ask_for_preparation
from xtr_security_two_factor.provider.prepare_two_factor_provider import (
    prepare_two_factor_provider,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface

pytestmark = pytest.mark.anyio


def _pending() -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), "main", ["email", "totp"], 1_700_000_000)


def _storing(token: TokenInterface | None) -> TokenStorage:
    storage = TokenStorage()
    storage.set_token(token)
    return storage


def _answered(asked: TwoFactorToken | None, realm: str = "default") -> ResponseEvent:
    """Return the response to a request that asked to prepare ``asked``'s provider, if any."""
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)
    if asked is not None:
        ask_for_preparation(request, asked, realm)
    return ResponseEvent(request, bag, 200, MutableHeaders())


def test_it_prepares_as_the_response_is_decided_before_the_session_keeps_the_token() -> None:
    assert listeners_declared_on(prepare_two_factor_provider) == (
        EventListenerDeclaration(ResponseEvent, priority=16),
    )


async def test_the_provider_asked_for_now_is_prepared_for_the_sign_ins_user() -> None:
    email, totp = FakeProvider(preparation=True), FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        TwoFactorProviderRegistry({"email": email, "totp": totp}),
        _storing(pending),
    )

    assert (email.prepared, totp.prepared) == (["ada"], [])


async def test_the_provider_is_prepared_in_the_realm_the_ask_carries() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending, "staff"),
        TwoFactorProviderRegistry({"email": email}),
        _storing(pending),
    )

    assert email.realms == ["staff"]


async def test_the_provider_prepared_is_recorded_on_the_pending_token() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        TwoFactorProviderRegistry({"email": FakeProvider(preparation=True)}),
        _storing(pending),
    )

    assert pending.is_two_factor_provider_prepared("email")


async def test_a_provider_already_prepared_is_not_prepared_again() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()
    pending.set_two_factor_provider_prepared("email")

    await prepare_two_factor_provider(
        _answered(pending),
        TwoFactorProviderRegistry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == []


async def test_a_request_that_asked_nothing_prepares_nothing() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(None),
        TwoFactorProviderRegistry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == []


@pytest.mark.parametrize(
    "stored",
    [None, a_first_factor_token()],
    ids=["logged-out", "finished"],
)
async def test_a_sign_in_no_longer_pending_prepares_nothing(stored: TokenInterface | None) -> None:
    email = FakeProvider(preparation=True)

    await prepare_two_factor_provider(
        _answered(_pending()),
        TwoFactorProviderRegistry({"email": email}),
        _storing(stored),
    )

    assert email.prepared == []


async def test_a_provider_no_longer_registered_prepares_nothing() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        TwoFactorProviderRegistry({"totp": FakeProvider(preparation=True)}),
        _storing(pending),
    )

    assert not pending.is_two_factor_provider_prepared("email")


async def test_a_sign_in_owing_no_provider_prepares_nothing() -> None:
    totp = FakeProvider(preparation=True)
    pending = TwoFactorToken(a_first_factor_token(), "main", [], 1_700_000_000)

    await prepare_two_factor_provider(
        _answered(pending),
        TwoFactorProviderRegistry({"totp": totp}),
        _storing(pending),
    )

    assert totp.prepared == []

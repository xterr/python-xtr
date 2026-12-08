"""Preparing, once the response is decided, the provider a pending sign-in was asked to prepare."""

from __future__ import annotations

from collections.abc import MutableMapping
from typing import TYPE_CHECKING, cast, final, override

import pytest
from starlette.datastructures import MutableHeaders
from xtr_event_dispatcher.decorator import EventListenerDeclaration, listeners_declared_on
from xtr_http_kernel import ResponseEvent
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.providers import FakeProvider
from tests.support.sign_in import a_first_factor_token, a_request
from tests.support.submissions import in_a_session
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.email._send_notices import take_send_notice
from xtr_security_two_factor.exception import AuthCodeNotSentError
from xtr_security_two_factor.provider._preparation_asks import ask_for_preparation
from xtr_security_two_factor.provider.prepare_two_factor_provider import (
    prepare_two_factor_provider,
)
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

if TYPE_CHECKING:
    from xtr_http_foundation import Session
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

pytestmark = pytest.mark.anyio


@final
class _UnsendableProvider(TwoFactorProviderInterface):
    """A provider whose code the mailer cannot send."""

    @override
    async def begin_authentication(self, context: AuthenticationContextInterface) -> bool:
        return True

    @override
    def needs_preparation(self) -> bool:
        return True

    @override
    async def prepare_authentication(self, user: UserInterface, realm: str = "default") -> None:
        raise AuthCodeNotSentError("The transport refused the email.")

    @override
    async def validate_authentication_code(
        self,
        user: UserInterface,
        authentication_code: str,
        realm: str = "default",
    ) -> bool:
        return False

    @override
    def get_authentication_method(self) -> str:
        return "otp"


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


def _answered_in_a_session(asked: TwoFactorToken) -> tuple[ResponseEvent, Session]:
    """Return the response to a stateful firewall's request that asked to prepare ``asked``."""
    request, session = in_a_session(a_request())
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    assert isinstance(bag, MutableMapping)
    ask_for_preparation(request, asked)
    event = ResponseEvent(request, cast("MutableMapping[str, object]", bag), 200, MutableHeaders())
    return event, session


async def test_a_code_the_mailer_could_not_send_fails_nothing_and_is_told_once() -> None:
    pending = _pending()
    answered, session = _answered_in_a_session(pending)

    await prepare_two_factor_provider(
        answered,
        TwoFactorProviderRegistry({"email": _UnsendableProvider()}),
        _storing(pending),
    )

    assert (await take_send_notice(session)).send_failed is True
    assert (await take_send_notice(session)).send_failed is False


async def test_a_provider_whose_code_could_not_be_sent_is_left_unprepared() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered_in_a_session(pending)[0],
        TwoFactorProviderRegistry({"email": _UnsendableProvider()}),
        _storing(pending),
    )

    assert not pending.is_two_factor_provider_prepared("email")


async def test_a_code_not_sent_on_a_request_with_no_session_fails_nothing() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        TwoFactorProviderRegistry({"email": _UnsendableProvider()}),
        _storing(pending),
    )

    assert not pending.is_two_factor_provider_prepared("email")

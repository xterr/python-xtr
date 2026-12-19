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

from tests.support.providers import FakeProvider, a_registry
from tests.support.sign_in import a_first_factor_token, a_request
from tests.support.submissions import in_a_session
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.email._send_notices import (
    SendNotice,
    note_send_failed,
    read_send_notice,
)
from xtr_security_two_factor.event.two_factor_authentication_form_event import (
    TwoFactorAuthenticationFormEvent,
)
from xtr_security_two_factor.exception import AuthCodeNotSentError
from xtr_security_two_factor.provider._preparation_asks import ask_for_preparation
from xtr_security_two_factor.provider.prepare_two_factor_provider import (
    prepare_two_factor_provider,
    prepare_two_factor_provider_for_the_form,
)
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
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


def _answered(
    asked: TwoFactorToken | None, realm: str = "default", *, status: int = 200
) -> ResponseEvent:
    """Return the ``status`` response to a request that asked to prepare ``asked``'s provider."""
    bag: dict[str, object] = {}
    request = a_request().with_attribute(SecurityRequestAttributes.STATE_BAG, bag)
    if asked is not None:
        ask_for_preparation(request, asked, realm)
    return ResponseEvent(request, bag, status, MutableHeaders())


def test_it_prepares_as_the_response_is_decided_before_the_session_keeps_the_token() -> None:
    assert listeners_declared_on(prepare_two_factor_provider) == (
        EventListenerDeclaration(ResponseEvent, priority=16),
    )


async def test_the_provider_asked_for_now_is_prepared_for_the_sign_ins_user() -> None:
    email, totp = FakeProvider(preparation=True), FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        a_registry({"email": email, "totp": totp}),
        _storing(pending),
    )

    assert (email.prepared, totp.prepared) == (["ada"], [])


async def test_the_provider_is_prepared_in_the_realm_the_ask_carries() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending, "staff"),
        a_registry({"email": email}),
        _storing(pending),
    )

    assert email.realms == ["staff"]


async def test_the_provider_prepared_is_recorded_on_the_pending_token() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        a_registry({"email": FakeProvider(preparation=True)}),
        _storing(pending),
    )

    assert pending.is_two_factor_provider_prepared("email")


async def test_a_provider_already_prepared_is_not_prepared_again() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()
    pending.set_two_factor_provider_prepared("email")

    await prepare_two_factor_provider(
        _answered(pending),
        a_registry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == []


async def test_a_request_that_asked_nothing_prepares_nothing() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(None),
        a_registry({"email": email}),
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
        a_registry({"email": email}),
        _storing(stored),
    )

    assert email.prepared == []


async def test_a_provider_no_longer_registered_prepares_nothing() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        a_registry({"totp": FakeProvider(preparation=True)}),
        _storing(pending),
    )

    assert not pending.is_two_factor_provider_prepared("email")


async def test_a_sign_in_owing_no_provider_prepares_nothing() -> None:
    totp = FakeProvider(preparation=True)
    pending = TwoFactorToken(a_first_factor_token(), "main", [], 1_700_000_000)

    await prepare_two_factor_provider(
        _answered(pending),
        a_registry({"totp": totp}),
        _storing(pending),
    )

    assert totp.prepared == []


@pytest.mark.parametrize("status", [500, 503])
async def test_a_server_error_sends_no_code(status: int) -> None:
    """A request that failed sends the user nothing, and records nothing prepared."""
    email = FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending, status=status),
        a_registry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == []
    assert not pending.is_two_factor_provider_prepared("email")


async def test_the_code_a_server_error_held_back_is_sent_when_the_form_is_shown() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()
    registry = a_registry({"email": email})
    await prepare_two_factor_provider(_answered(pending, status=500), registry, _storing(pending))
    announced, _ = _announced(pending)

    await prepare_two_factor_provider_for_the_form(announced, registry, _storing(pending))

    assert email.prepared == ["ada"]


@pytest.mark.parametrize("status", [302, 401, 499])
async def test_a_response_short_of_a_server_error_still_prepares(status: int) -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending, status=status),
        a_registry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == ["ada"]


def _answered_in_a_session(asked: TwoFactorToken) -> tuple[ResponseEvent, Session]:
    """Return the response to a stateful firewall's request that asked to prepare ``asked``."""
    request, session = in_a_session(a_request())
    bag = request.get_attribute(SecurityRequestAttributes.STATE_BAG)
    assert isinstance(bag, MutableMapping)
    ask_for_preparation(request, asked)
    event = ResponseEvent(request, cast("MutableMapping[str, object]", bag), 200, MutableHeaders())
    return event, session


async def test_a_code_the_mailer_could_not_send_fails_nothing_and_is_told_until_one_goes_out() -> (
    None
):
    pending = _pending()
    answered, session = _answered_in_a_session(pending)

    await prepare_two_factor_provider(
        answered,
        a_registry({"email": _UnsendableProvider()}),
        _storing(pending),
    )

    assert (await read_send_notice(session)).send_failed is True
    assert (await read_send_notice(session)).send_failed is True


async def test_a_provider_whose_code_could_not_be_sent_is_not_asked_again() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered_in_a_session(pending)[0],
        a_registry({"email": _UnsendableProvider()}),
        _storing(pending),
    )

    assert pending.is_two_factor_provider_prepared("email")


async def test_a_code_not_sent_on_a_request_with_no_session_fails_nothing() -> None:
    pending = _pending()

    await prepare_two_factor_provider(
        _answered(pending),
        a_registry({"email": _UnsendableProvider()}),
        _storing(pending),
    )

    assert pending.is_two_factor_provider_prepared("email")


async def test_a_first_preparation_forgets_what_an_earlier_sign_in_was_told() -> None:
    pending = _pending()
    answered, session = _answered_in_a_session(pending)
    await note_send_failed(session)

    await prepare_two_factor_provider(
        answered,
        a_registry({"email": FakeProvider(preparation=True)}),
        _storing(pending),
    )

    assert await read_send_notice(session) == SendNotice()


# As the code form is announced


def test_the_code_form_is_prepared_as_it_is_announced_after_the_ask() -> None:
    assert listeners_declared_on(prepare_two_factor_provider_for_the_form) == (
        EventListenerDeclaration(TwoFactorAuthenticationFormEvent, priority=-16),
    )


def _announced(asked: TwoFactorToken) -> tuple[TwoFactorAuthenticationFormEvent, ResponseEvent]:
    """Return the code form's announcement asking to prepare ``asked``, and its response."""
    bag: dict[str, object] = {}
    request = a_request("/2fa").with_attribute(SecurityRequestAttributes.STATE_BAG, bag)
    ask_for_preparation(request, asked)
    return (
        TwoFactorAuthenticationFormEvent(request, asked, "main"),
        ResponseEvent(request, bag, 200, MutableHeaders()),
    )


async def test_the_code_form_prepares_its_provider_before_the_page_renders() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()
    announced, _ = _announced(pending)

    await prepare_two_factor_provider_for_the_form(
        announced,
        a_registry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == ["ada"]
    assert pending.is_two_factor_provider_prepared("email")


async def test_a_code_form_prepared_as_announced_is_not_prepared_again_by_its_response() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()
    announced, answered = _announced(pending)
    registry = a_registry({"email": email})

    await prepare_two_factor_provider_for_the_form(announced, registry, _storing(pending))
    await prepare_two_factor_provider(answered, registry, _storing(pending))

    assert email.prepared == ["ada"]


async def test_a_code_form_announced_with_no_ask_prepares_nothing() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()
    bag: dict[str, object] = {}
    request = a_request("/2fa").with_attribute(SecurityRequestAttributes.STATE_BAG, bag)

    await prepare_two_factor_provider_for_the_form(
        TwoFactorAuthenticationFormEvent(request, pending, "main"),
        a_registry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == []


async def test_a_code_form_announced_with_no_state_prepares_nothing() -> None:
    email = FakeProvider(preparation=True)
    pending = _pending()

    await prepare_two_factor_provider_for_the_form(
        TwoFactorAuthenticationFormEvent(a_request("/2fa"), pending, "main"),
        a_registry({"email": email}),
        _storing(pending),
    )

    assert email.prepared == []

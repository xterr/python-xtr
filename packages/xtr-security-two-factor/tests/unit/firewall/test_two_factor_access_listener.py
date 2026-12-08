"""The firewall's step holding a pending sign-in to the paths of its second step."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock
from xtr_http_kernel import RequestEvent
from xtr_http_kernel.bridge import ResponseFactory, StarletteHttpFactory
from xtr_http_message.factory import HttpFactory
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_http.decorator.firewall_listener_order import firewall_listener_order_of
from xtr_security_http.firewall.access_listener import AccessListener
from xtr_security_http.http_utils import HttpUtils
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.announcements import Announcements
from tests.support.answers import OWED, Answers
from tests.support.decisions import an_access_map
from tests.support.sign_in import a_first_factor_token, a_request
from tests.support.trusted_devices import TrustedDevices
from xtr_security_two_factor._parked_sign_in import parked_sign_in
from xtr_security_two_factor.authentication.authentication_required_handler_interface import (
    AuthenticationRequiredHandlerInterface,
)
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authorization.two_factor_access_decider import (
    TwoFactorAccessDecider,
)
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext
from xtr_security_two_factor.event import (
    TwoFactorAuthenticationFormEvent,
    TwoFactorAuthenticationRequiredEvent,
)
from xtr_security_two_factor.exception import ExpiredTwoFactorAuthenticationError
from xtr_security_two_factor.firewall.two_factor_access_listener import TwoFactorAccessListener
from xtr_security_two_factor.trusted_device.trusted_device_manager_interface import (
    TrustedDeviceManagerInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_message_contracts import ResponseInterface, ServerRequestInterface
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

pytestmark = pytest.mark.anyio

#: When the pending sign-ins of these tests started.
_NOW = 1_700_000_000

#: How many seconds they last.
_LIFETIME = 600


@final
class _KernelAnswer(AuthenticationRequiredHandlerInterface):
    """Answers with the kernel's own response: a message the framework sends as it is."""

    def __init__(self) -> None:
        self.response = ResponseFactory().create_response(OWED)

    @override
    async def on_authentication_required(
        self,
        request: ServerRequestInterface,
        token: TokenInterface,
    ) -> ResponseInterface:
        return self.response


def _pending(
    provider_names: Sequence[str] = ("totp", "email"),
    firewall_name: str = "main",
) -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), firewall_name, provider_names, _NOW)


def _storing(token: TokenInterface | None) -> TokenStorage:
    storage = TokenStorage()
    storage.set_token(token)
    return storage


def _announcements() -> Announcements:
    return Announcements(TwoFactorAuthenticationFormEvent, TwoFactorAuthenticationRequiredEvent)


def _listener(
    storage: TokenStorage,
    *,
    announcements: Announcements | None = None,
    answer: AuthenticationRequiredHandlerInterface | None = None,
    seconds_later: int = 0,
    csrf_token_id: str | None = None,
    multi_factor: bool = False,
    trusted_device_manager: TrustedDeviceManagerInterface | None = None,
) -> TwoFactorAccessListener:
    http_utils = HttpUtils(HttpFactory())
    return TwoFactorAccessListener(
        storage,
        TwoFactorAccessDecider(an_access_map(), http_utils, logout_path="/logout"),
        answer if answer is not None else Answers(),
        (announcements if announcements is not None else _announcements()).dispatcher,
        http_utils=http_utils,
        bridge=StarletteHttpFactory(),
        firewall_name="main",
        check_path="/2fa_check",
        auth_form_path="/2fa",
        pending_lifetime=_LIFETIME,
        auth_code_parameter_name="_auth_code",
        trusted_parameter_name="_trusted",
        csrf_parameter="_csrf_token",
        csrf_token_id=csrf_token_id,
        logout_path="/logout",
        realm="staff",
        multi_factor=multi_factor,
        trusted_device_manager=trusted_device_manager,
        clock=MockClock(datetime.fromtimestamp(_NOW + seconds_later, tz=UTC)),
    )


async def _requested(listener: TwoFactorAccessListener, path: str) -> RequestEvent:
    event = RequestEvent(a_request(path), {})
    await listener.authenticate(event)
    return event


# Where it runs


def test_it_runs_once_the_token_is_known_and_before_the_access_rules() -> None:
    order = firewall_listener_order_of(TwoFactorAccessListener)

    assert TwoFactorAccessListener.get_priority() == -220
    assert order is not None
    assert order.before == (AccessListener,)


async def test_it_takes_part_while_a_sign_in_of_its_firewall_is_pending() -> None:
    assert await _listener(_storing(_pending())).supports(a_request("/inbox")) is True


async def test_it_takes_part_for_a_sign_in_a_firewall_sharing_its_context_began() -> None:
    # The storage holds the security context's token: a firewall sharing it
    # runs the same step, or the bundle refuses it.
    storage = _storing(_pending(firewall_name="admin"))

    assert await _listener(storage).supports(a_request("/inbox")) is True


@pytest.mark.parametrize(
    "token",
    [None, a_first_factor_token()],
    ids=["nobody", "signed-in"],
)
async def test_it_takes_no_part_otherwise(token: TokenInterface | None) -> None:
    assert await _listener(_storing(token)).supports(a_request("/inbox")) is False


# A pending sign-in's paths


async def test_a_path_open_to_anyone_goes_on() -> None:
    event = await _requested(_listener(_storing(_pending())), "/login")

    assert event.response is None


async def test_the_check_path_goes_on_to_the_authenticator() -> None:
    announcements = _announcements()

    event = await _requested(
        _listener(_storing(_pending()), announcements=announcements),
        "/2fa_check",
    )

    assert event.response is None
    assert announcements.events == []


async def test_the_form_path_goes_on_once_the_form_is_announced() -> None:
    pending = _pending()
    announcements = _announcements()

    event = await _requested(_listener(_storing(pending), announcements=announcements), "/2fa")

    assert event.response is None
    [announced] = announcements.events
    assert isinstance(announced, TwoFactorAuthenticationFormEvent)
    assert (announced.get_token(), announced.get_firewall_name()) == (pending, "main")


async def test_the_form_is_announced_with_the_requests_state() -> None:
    announcements = _announcements()
    event = RequestEvent(a_request("/2fa"), {})

    await _listener(_storing(_pending()), announcements=announcements).authenticate(event)

    [announced] = announcements.events
    assert isinstance(announced, TwoFactorAuthenticationFormEvent)
    bag = announced.get_request().get_attribute(SecurityRequestAttributes.STATE_BAG)
    assert bag is event.state


async def test_the_logout_path_goes_on_whatever_the_rules_ask() -> None:
    event = await _requested(_listener(_storing(_pending())), "/logout")

    assert event.response is None


@pytest.mark.parametrize(
    "path",
    ["/inbox", "/account", "/admin"],
    ids=["someone-signed-in", "a-finished-sign-in", "a-role"],
)
async def test_any_other_path_waits_for_the_second_factor(path: str) -> None:
    event = await _requested(_listener(_storing(_pending())), path)

    assert event.response is not None
    assert event.response.status_code == OWED


async def test_a_path_waiting_for_the_second_factor_is_announced_required() -> None:
    pending = _pending()
    announcements = _announcements()

    _ = await _requested(_listener(_storing(pending), announcements=announcements), "/account")

    [announced] = announcements.events
    assert isinstance(announced, TwoFactorAuthenticationRequiredEvent)
    assert (announced.get_token(), announced.get_firewall_name()) == (pending, "main")


async def test_the_kernels_own_response_is_answered_as_it_is() -> None:
    answer = _KernelAnswer()

    event = await _requested(_listener(_storing(_pending()), answer=answer), "/account")

    assert event.response is answer.response


# The pending sign-in parked for later


async def test_the_pending_sign_in_is_parked_on_the_request() -> None:
    pending = _pending()

    event = await _requested(_listener(_storing(pending)), "/login")

    parked = parked_sign_in(event.state)
    assert parked is not None
    assert parked.token is pending


async def test_the_realm_and_the_form_path_are_parked_with_it() -> None:
    event = await _requested(_listener(_storing(_pending())), "/login")

    parked = parked_sign_in(event.state)
    assert parked is not None
    assert (parked.realm, parked.auth_form_path) == ("staff", "/2fa")


async def test_the_form_it_is_asked_for_a_code_on_is_parked_with_it() -> None:
    event = await _requested(_listener(_storing(_pending())), "/2fa")

    parked = parked_sign_in(event.state)
    assert parked is not None
    assert parked.form == TwoFactorFormContext(
        firewall_name="main",
        provider_name="totp",
        other_provider_names=("email",),
        auth_code_parameter_name="_auth_code",
        trusted_parameter_name="_trusted",
        csrf_parameter_name="_csrf_token",
        csrf_token_id=None,
        check_path="/2fa_check",
        logout_path="/logout",
    )


async def test_the_parked_form_names_its_forgery_token_when_it_carries_one() -> None:
    listener = _listener(_storing(_pending()), csrf_token_id="two_factor")

    event = await _requested(listener, "/2fa")

    parked = parked_sign_in(event.state)
    assert parked is not None
    assert parked.form.csrf_token_id == "two_factor"


@final
class _RefusingManager(TrustedDeviceManagerInterface):
    """A manager letting nobody trust a browser, and trusting none."""

    @override
    async def can_set_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
    ) -> bool:
        return False

    @override
    async def add_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> None:
        raise AssertionError

    @override
    async def is_trusted_device(
        self,
        user: UserInterface,
        request: ServerRequestInterface,
        firewall_name: str,
        *,
        realm: str = "default",
    ) -> bool:
        return False

    @override
    async def forget(self, device: TrustedDeviceInterface) -> None:
        raise AssertionError

    @override
    async def forget_all(self, user_identifier: str, *, realm: str = "default") -> None:
        raise AssertionError


async def _offers_trust(listener: TwoFactorAccessListener) -> bool:
    parked = parked_sign_in((await _requested(listener, "/2fa")).state)
    assert parked is not None
    return parked.form.display_trusted_option


async def test_the_form_offers_to_trust_the_browser_where_users_may() -> None:
    listener = _listener(_storing(_pending()), trusted_device_manager=TrustedDevices().manager)

    assert await _offers_trust(listener)


async def test_the_form_offers_no_trust_where_users_may_trust_no_browser() -> None:
    assert not await _offers_trust(_listener(_storing(_pending())))


async def test_the_form_offers_no_trust_to_a_user_the_manager_refuses() -> None:
    listener = _listener(_storing(_pending()), trusted_device_manager=_RefusingManager())

    assert not await _offers_trust(listener)


async def test_proving_every_factor_the_form_offers_trust_only_for_the_last_one() -> None:
    manager = TrustedDevices().manager
    owing_two = _listener(_storing(_pending()), multi_factor=True, trusted_device_manager=manager)
    owing_one = _listener(
        _storing(_pending(("email",))),
        multi_factor=True,
        trusted_device_manager=manager,
    )

    assert not await _offers_trust(owing_two)
    assert await _offers_trust(owing_one)


# A pending sign-in kept too long


async def test_a_pending_sign_in_within_its_lifetime_goes_on() -> None:
    event = await _requested(
        _listener(_storing(_pending()), seconds_later=_LIFETIME - 1),
        "/login",
    )

    assert event.response is None


async def test_a_pending_sign_in_past_its_lifetime_starts_the_sign_in_again() -> None:
    listener = _listener(_storing(_pending()), seconds_later=_LIFETIME)

    with pytest.raises(ExpiredTwoFactorAuthenticationError):
        _ = await _requested(listener, "/login")


async def test_a_pending_sign_in_past_its_lifetime_is_dropped() -> None:
    storage = _storing(_pending())

    with pytest.raises(ExpiredTwoFactorAuthenticationError):
        _ = await _requested(_listener(storage, seconds_later=_LIFETIME), "/2fa")

    assert storage.get_token() is None


# What it leaves alone


@pytest.mark.parametrize(
    "token",
    [None, a_first_factor_token()],
    ids=["nobody", "signed-in"],
)
async def test_a_request_with_no_pending_sign_in_is_left_alone(
    token: TokenInterface | None,
) -> None:
    event = await _requested(_listener(_storing(token)), "/account")

    assert event.response is None
    assert parked_sign_in(event.state) is None


async def test_a_sign_in_another_firewall_of_its_context_began_is_held_back_too() -> None:
    event = await _requested(_listener(_storing(_pending(firewall_name="admin"))), "/account")

    assert event.response is not None
    assert event.response.status_code == OWED

"""A code checked through the firewall's authenticator manager, as a login runs it.

The manager runs the whole login — the passport check, the badges, the token,
the account's post-check, the success — so these tests show that the provider a
code proved is recorded on the pending sign-in only once all of it succeeded: a
refusal after the code check leaves it owed, and a user proving every factor
they enrolled is asked for each in turn.
"""

from __future__ import annotations

from datetime import UTC, datetime
from typing import TYPE_CHECKING

import pytest
from xtr_clock import MockClock
from xtr_event_dispatcher import EventDispatcher
from xtr_http_message.factory import HttpFactory
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.event.authentication_success_event import AuthenticationSuccessEvent
from xtr_security_core.exception import DisabledError
from xtr_security_http._security_state import security_state_of
from xtr_security_http.authentication.authenticator_manager import AuthenticatorManager
from xtr_security_http.http_utils import HttpUtils

from tests.support.answers import FAILED, FINISHED, OWED, Answers
from tests.support.providers import FakeProvider
from tests.support.sign_in import a_first_factor_token
from tests.support.submissions import a_submission
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authenticator.two_factor_authenticator import TwoFactorAuthenticator
from xtr_security_two_factor.event_listener.check_two_factor_code_listener import (
    CheckTwoFactorCodeListener,
)
from xtr_security_two_factor.provider.two_factor_provider_registry import (
    TwoFactorProviderRegistry,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_http_message_contracts import ResponseInterface

pytestmark = pytest.mark.anyio

#: The code each provider of these tests accepts.
_TOTP_CODE, _EMAIL_CODE = "111111", "222222"

#: The priority the account's post-check runs at on the authentication success.
_ACCOUNT_POST_CHECK = 256

#: When the pending sign-ins of these tests started, and the clock's reading.
_NOW = 1_700_000_000


def _pending(provider_names: Sequence[str] = ("totp",)) -> TwoFactorToken:
    """Return a pending sign-in on ``main`` whose providers were all prepared."""
    pending = TwoFactorToken(a_first_factor_token(), "main", provider_names, _NOW)
    for provider_name in provider_names:
        pending.set_two_factor_provider_prepared(provider_name)
    return pending


def _dispatcher() -> EventDispatcher:
    """Return a firewall's dispatcher, checking codes with two providers."""
    dispatcher = EventDispatcher()
    dispatcher.add_subscriber(
        CheckTwoFactorCodeListener(
            TwoFactorProviderRegistry(
                {"totp": FakeProvider(_TOTP_CODE), "email": FakeProvider(_EMAIL_CODE)},
            ),
            EventDispatcher(),
        ),
    )
    return dispatcher


async def _submit(
    code: str,
    storage: TokenStorage,
    dispatcher: EventDispatcher,
    *,
    multi_factor: bool = False,
    enable_csrf: bool = False,
) -> ResponseInterface | None:
    """Submit ``code`` to the check path, through the manager of the ``main`` firewall."""
    answers = Answers()
    authenticator = TwoFactorAuthenticator(
        storage,
        EventDispatcher(),
        HttpUtils(HttpFactory()),
        success_handler=answers,
        failure_handler=answers,
        authentication_required_handler=answers,
        firewall_name="main",
        check_path="/2fa_check",
        post_only=True,
        auth_code_parameter_name="_auth_code",
        multi_factor=multi_factor,
        pending_lifetime=600,
        enable_csrf=enable_csrf,
        csrf_parameter="_csrf_token",
        csrf_token_id="two_factor",
        clock=MockClock(datetime.fromtimestamp(_NOW, tz=UTC)),
    )
    manager = AuthenticatorManager([authenticator], storage, dispatcher, "main")
    return await manager.execute_authenticators(
        [authenticator],
        a_submission(fields={"_auth_code": code}),
        security_state_of({}),
    )


def _storing(token: TwoFactorToken) -> TokenStorage:
    storage = TokenStorage()
    storage.set_token(token)
    return storage


async def test_a_right_code_finishes_the_sign_in() -> None:
    pending = _pending()
    storage = _storing(pending)

    response = await _submit(_TOTP_CODE, storage, _dispatcher())

    assert response is not None
    assert response.get_status_code() == FINISHED
    assert storage.get_token() is pending.get_authenticated_token()


async def test_a_right_code_is_recorded_once_the_sign_in_finished() -> None:
    pending = _pending()

    _ = await _submit(_TOTP_CODE, _storing(pending), _dispatcher())

    assert pending.get_two_factor_providers() == ()


async def test_a_wrong_code_leaves_the_pending_sign_in_as_it_was() -> None:
    pending = _pending()
    storage = _storing(pending)

    response = await _submit("000000", storage, _dispatcher())

    assert response is not None
    assert response.get_status_code() == FAILED
    assert storage.get_token() is pending
    assert pending.get_two_factor_providers() == ("totp",)


async def test_a_refusal_after_a_right_code_leaves_the_provider_owed() -> None:
    pending = _pending()
    storage = _storing(pending)
    dispatcher = _dispatcher()

    def refuse_the_account(event: AuthenticationSuccessEvent) -> None:
        raise DisabledError(event.get_authentication_token().get_user(), "Disabled meanwhile.")

    dispatcher.add_listener(AuthenticationSuccessEvent, refuse_the_account, _ACCOUNT_POST_CHECK)

    response = await _submit(_TOTP_CODE, storage, dispatcher)

    assert response is not None
    assert response.get_status_code() == FAILED
    assert storage.get_token() is pending
    assert pending.get_two_factor_providers() == ("totp",)


async def test_a_forgery_token_nothing_vouched_for_leaves_the_provider_owed() -> None:
    pending = _pending()
    storage = _storing(pending)

    response = await _submit(_TOTP_CODE, storage, _dispatcher(), enable_csrf=True)

    assert response is not None
    assert response.get_status_code() == FAILED
    assert pending.get_two_factor_providers() == ("totp",)


async def test_a_right_code_asks_for_the_next_factor_when_all_are_owed() -> None:
    pending = _pending(("totp", "email"))
    storage = _storing(pending)

    response = await _submit(_TOTP_CODE, storage, _dispatcher(), multi_factor=True)

    assert response is not None
    assert response.get_status_code() == OWED
    assert storage.get_token() is pending
    assert pending.get_two_factor_providers() == ("email",)


async def test_the_last_factor_owed_finishes_the_sign_in_when_all_are_owed() -> None:
    pending = _pending(("totp", "email"))
    storage = _storing(pending)
    dispatcher = _dispatcher()
    _ = await _submit(_TOTP_CODE, storage, dispatcher, multi_factor=True)

    response = await _submit(_EMAIL_CODE, storage, dispatcher, multi_factor=True)

    assert response is not None
    assert response.get_status_code() == FINISHED
    finished = pending.get_authenticated_token()
    assert storage.get_token() is finished
    assert finished.get_attribute(TwoFactorTokenAttributes.COMPLETE) is True
    assert pending.get_two_factor_providers() == ()

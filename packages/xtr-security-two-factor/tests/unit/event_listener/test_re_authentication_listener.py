"""Keeping a re-authentication asked for until the second factor answers it too."""

from __future__ import annotations

import pytest
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_http._security_state import security_state_of
from xtr_security_http.event.login_success_event import LoginSuccessEvent
from xtr_security_http.security_request_attributes import SecurityRequestAttributes

from tests.support.logins import a_login_success
from tests.support.sign_in import a_first_factor_token, a_passport, a_request
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)
from xtr_security_two_factor.event_listener.re_authentication_listener import (
    PRIORITY,
    ReAuthenticationListener,
)

pytestmark = pytest.mark.anyio

_ASKED = "oidc_prompt_login"


def _pending(*, asked: str | None = _ASKED) -> TwoFactorToken:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)
    if asked is not None:
        pending.set_attribute(TwoFactorTokenAttributes.RE_AUTHENTICATION, asked)
    return pending


async def _session(*, marked: bool = False) -> Session:
    session = Session(MemorySessionStorage())
    if marked:
        await session.set(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE, _ASKED)
    return session


def _login(
    session: Session | None,
    token: TwoFactorToken | None = None,
    *,
    proven: bool = False,
) -> LoginSuccessEvent:
    """Return the success of a login whose request parked ``session``.

    With a pending ``token``, the login left a second step owed; without one,
    it finished — through a proven code when told so, through its first
    factor alone otherwise.
    """
    bag: dict[str, object] = {}
    if session is not None:
        security_state_of(bag).attributes[SecurityRequestAttributes.SESSION] = session
    request = a_request("/login_check").with_attribute(SecurityRequestAttributes.STATE_BAG, bag)
    if token is not None:
        return a_login_success(token, request=request)
    finished = a_first_factor_token()
    passport = a_passport(finished.get_user(), methods=())
    if proven:
        credentials = TwoFactorCodeCredentials(_pending(), "123456")
        _ = passport.add_badge(credentials)
        credentials.mark_resolved()
    return a_login_success(finished, passport, request=request)


async def _asked(session: Session) -> object:
    return await session.get(SecurityRequestAttributes.RE_AUTHENTICATION_ATTRIBUTE)


def test_it_listens_to_a_successful_login_at_the_default_priority() -> None:
    assert ReAuthenticationListener.get_subscribed_events() == {
        LoginSuccessEvent: ("on_successful_login", PRIORITY),
    }
    assert PRIORITY == 0


async def test_a_pending_step_asks_again_for_the_re_authentication_its_password_answered() -> None:
    session = await _session()

    await ReAuthenticationListener().on_successful_login(_login(session, _pending()))

    assert await _asked(session) == _ASKED


async def test_a_pending_step_answering_no_re_authentication_asks_for_none() -> None:
    session = await _session()

    await ReAuthenticationListener().on_successful_login(_login(session, _pending(asked=None)))

    assert await _asked(session) is None


async def test_a_login_a_proven_code_finished_ends_the_re_authentication() -> None:
    session = await _session(marked=True)

    await ReAuthenticationListener().on_successful_login(_login(session, proven=True))

    assert await _asked(session) is None


async def test_a_login_proving_no_code_leaves_the_re_authentication_asked_for() -> None:
    session = await _session(marked=True)

    await ReAuthenticationListener().on_successful_login(_login(session))

    assert await _asked(session) == _ASKED


async def test_a_login_with_no_session_is_left_alone() -> None:
    await ReAuthenticationListener().on_successful_login(_login(None, _pending()))

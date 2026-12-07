"""Holding a remembered login's cookie back until its second step is done."""

from __future__ import annotations

import json
from typing import TYPE_CHECKING, cast

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_security_http.authenticator.passport.badge.remember_me_badge import RememberMeBadge
from xtr_security_http.event.login_success_event import LoginSuccessEvent
from xtr_security_http.session import SessionTokenSerializer

from tests.support.logins import a_login_success
from tests.support.sign_in import a_first_factor_token, a_passport
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)
from xtr_security_two_factor.event_listener.suppress_remember_me_listener import (
    PRIORITY,
    SuppressRememberMeListener,
)

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface


def _pending() -> TwoFactorToken:
    """Return a pending step over a password's token."""
    return TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)


def _login(token: TokenInterface, badge: RememberMeBadge | None) -> LoginSuccessEvent:
    """Return the success of a login that settled on ``token``, carrying ``badge`` when given."""
    passport = a_passport(token.get_user())
    if badge is not None:
        _ = passport.add_badge(badge)
    return a_login_success(token, passport)


def _asked() -> RememberMeBadge:
    """Return a badge the login enabled: it asked to be remembered."""
    return RememberMeBadge().enable()


def test_it_listens_between_the_ask_and_the_cookie() -> None:
    assert SuppressRememberMeListener.get_subscribed_events() == {
        LoginSuccessEvent: ("on_successful_login", -48),
    }


def test_a_pending_login_that_asked_to_be_remembered_sets_no_cookie() -> None:
    badge = _asked()

    SuppressRememberMeListener().on_successful_login(_login(_pending(), badge))

    assert not badge.is_enabled()


def test_a_pending_login_that_asked_to_be_remembered_is_marked_to_ask_again() -> None:
    pending = _pending()

    SuppressRememberMeListener().on_successful_login(_login(pending, _asked()))

    assert pending.get_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME) is True


def test_the_mark_is_the_pending_tokens_own_not_the_first_factors() -> None:
    pending = _pending()

    SuppressRememberMeListener().on_successful_login(_login(pending, _asked()))

    assert not pending.get_authenticated_token().has_attribute(
        TwoFactorTokenAttributes.USE_REMEMBER_ME,
    )


def test_the_mark_survives_the_session_the_pending_token_is_kept_in() -> None:
    pending = _pending()
    SuppressRememberMeListener().on_successful_login(_login(pending, _asked()))
    serializer = SessionTokenSerializer()

    kept = serializer.decode(cast("object", json.loads(json.dumps(serializer.encode(pending)))))

    assert kept is not None
    assert kept.get_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME) is True


def test_a_pending_login_that_did_not_ask_is_not_marked() -> None:
    pending = _pending()

    SuppressRememberMeListener().on_successful_login(_login(pending, RememberMeBadge()))

    assert not pending.has_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME)


def test_a_pending_login_through_an_authenticator_offering_no_cookie_is_not_marked() -> None:
    pending = _pending()

    SuppressRememberMeListener().on_successful_login(_login(pending, None))

    assert not pending.has_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME)


def test_a_finished_login_keeps_its_cookie() -> None:
    badge = _asked()
    finished = a_first_factor_token()

    SuppressRememberMeListener().on_successful_login(_login(finished, badge))

    assert badge.is_enabled()
    assert not finished.has_attribute(TwoFactorTokenAttributes.USE_REMEMBER_ME)


@pytest.mark.anyio
async def test_the_listener_setting_the_cookie_finds_the_ask_withdrawn() -> None:
    badge = RememberMeBadge()
    seen: list[bool] = []

    def ask(event: LoginSuccessEvent) -> None:
        del event
        _ = badge.enable()

    def set_the_cookie(event: LoginSuccessEvent) -> None:
        del event
        seen.append(badge.is_enabled())

    dispatcher = EventDispatcher()
    dispatcher.add_listener(LoginSuccessEvent, ask, PRIORITY + 16)
    dispatcher.add_listener(LoginSuccessEvent, set_the_cookie, PRIORITY - 16)
    dispatcher.add_subscriber(SuppressRememberMeListener())

    _ = await dispatcher.dispatch(_login(_pending(), badge))

    assert seen == [False]

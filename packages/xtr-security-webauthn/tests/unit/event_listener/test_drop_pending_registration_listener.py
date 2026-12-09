"""Dropping a session's pending passkey registrations once it signs in or out."""

from __future__ import annotations

import datetime
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_clock import MockClock
from xtr_http_foundation import MemorySessionStorage, Session
from xtr_security_core.exception import AuthenticationError
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.authenticator.abstract_authenticator import AbstractAuthenticator
from xtr_security_http.authenticator.passport.badge.user_badge import UserBadge
from xtr_security_http.authenticator.passport.self_validating_passport import (
    SelfValidatingPassport,
)
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)
from xtr_security_http.event.login_success_event import LoginSuccessEvent
from xtr_security_http.event.logout_event import LogoutEvent

from tests.support.sessions import a_request, in_a_session
from tests.unit.options_storage._items import ISSUED_AT, a_login_item, a_registration_item
from xtr_security_webauthn.event_listener.drop_pending_registration_listener import (
    DropPendingRegistrationListener,
)
from xtr_security_webauthn.options_storage.session_options_storage import SessionOptionsStorage

if TYPE_CHECKING:
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_security_http.authenticator.passport.passport import Passport

pytestmark = pytest.mark.anyio

_NOW = ISSUED_AT + datetime.timedelta(seconds=10)
_LOGIN_CHALLENGE = b"\x01" * 32


@final
class _AnyAuthenticator(AbstractAuthenticator):
    """The authenticator a login of these tests went through, never run itself."""

    __slots__ = ()

    @override
    def supports(self, request: ServerRequestInterface) -> bool:
        return False

    @override
    async def authenticate(self, request: ServerRequestInterface) -> Passport:
        raise AuthenticationError("Never run.")


def _token() -> PostAuthenticationToken:
    return PostAuthenticationToken(InMemoryUser("ada"), "main", [])


def _login(request: ServerRequestInterface) -> LoginSuccessEvent:
    passport = SelfValidatingPassport(UserBadge("ada"))
    return LoginSuccessEvent(_AnyAuthenticator(), passport, _token(), request, None, "main")


async def _waiting(session: Session) -> ServerRequestInterface:
    request = in_a_session(session)
    storage = SessionOptionsStorage(MockClock(_NOW))
    await storage.store(request, a_login_item(_LOGIN_CHALLENGE))
    await storage.store(request, a_registration_item())
    return request


async def _left(request: ServerRequestInterface) -> tuple[bool, bool]:
    storage = SessionOptionsStorage(MockClock(_NOW))
    registration = await storage.take(request, a_registration_item().options.challenge)
    login = await storage.take(request, _LOGIN_CHALLENGE)
    return registration is not None, login is not None


def test_it_hears_a_sign_in_after_the_others_and_a_sign_out_before_the_session_ends() -> None:
    assert DropPendingRegistrationListener.get_subscribed_events() == {
        LoginSuccessEvent: ("on_login_success", -16),
        LogoutEvent: ("on_logout", 16),
    }


async def test_a_sign_in_drops_the_pending_registrations_and_keeps_the_sign_ins() -> None:
    request = await _waiting(Session(MemorySessionStorage()))

    await DropPendingRegistrationListener().on_login_success(_login(request))

    assert await _left(request) == (False, True)


async def test_a_sign_out_drops_the_pending_registrations() -> None:
    request = await _waiting(Session(MemorySessionStorage()))

    await DropPendingRegistrationListener().on_logout(LogoutEvent(request, _token()))

    assert await _left(request) == (False, True)


async def test_a_request_in_no_session_is_left_alone() -> None:
    listener = DropPendingRegistrationListener()

    await listener.on_login_success(_login(a_request()))
    await listener.on_logout(LogoutEvent(a_request(), None))


async def test_an_invalidated_session_is_left_alone() -> None:
    session = Session(MemorySessionStorage())
    request = await _waiting(session)
    await session.invalidate()

    await DropPendingRegistrationListener().on_logout(LogoutEvent(request, _token()))

    assert await _left(request) == (False, False)

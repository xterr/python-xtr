"""Keeping a pending sign-in signed in while its user is reloaded between requests."""

from __future__ import annotations

from typing import TYPE_CHECKING, final

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_security_core.exception import AuthenticationError
from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent
from xtr_security_http.firewall.user_changed import has_user_changed

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.event_listener.pending_token_refresh_listener import (
    PRIORITY,
    PendingTokenRefreshListener,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

#: The hash a store keeps of the account's password.
_HASH = "$argon2id$hash"


@final
class _Account:
    """A user as a store loads it: a password, roles, and no comparison of its own."""

    def __init__(
        self,
        identifier: str = "ada",
        roles: Sequence[str] = ("ROLE_USER",),
        password: str = _HASH,
    ) -> None:
        self._identifier = identifier
        self._roles = tuple(roles)
        self._password = password

    def get_user_identifier(self) -> str:
        return self._identifier

    def get_roles(self) -> tuple[str, ...]:
        return self._roles

    def get_password(self) -> str | None:
        return self._password


def _pending(user: UserInterface) -> TwoFactorToken:
    """Return the pending step of a sign-in whose first factor proved ``user``."""
    return TwoFactorToken(a_first_factor_token(user), "main", ["totp"], 1_700_000_000)


def _check(
    token: TokenInterface,
    original_user: UserInterface,
    refreshed_user: UserInterface,
) -> CheckRefreshedUserEvent:
    """Return the check the context listener announces, seeded with the built-in verdict."""
    return CheckRefreshedUserEvent(
        token,
        original_user,
        refreshed_user,
        has_user_changed(token, original_user, refreshed_user),
    )


def test_the_built_in_comparison_reads_a_pending_token_as_a_changed_user() -> None:
    """The reason the listener exists: a pending token's roles are none of the user's."""
    original = _Account()
    pending = _pending(original)

    assert has_user_changed(pending, original, _Account())
    assert not has_user_changed(pending.get_authenticated_token(), original, _Account())


def test_a_pending_sign_in_whose_user_did_not_change_is_kept() -> None:
    original = _Account()
    event = _check(_pending(original), original, _Account())

    PendingTokenRefreshListener()(event)

    assert not event.is_user_changed()


def test_a_pending_sign_in_whose_user_lost_a_role_is_still_logged_out() -> None:
    original = _Account()
    event = _check(_pending(original), original, _Account(roles=()))

    PendingTokenRefreshListener()(event)

    assert event.is_user_changed()


def test_a_pending_sign_in_whose_password_changed_is_still_logged_out() -> None:
    original = _Account()
    event = _check(_pending(original), original, _Account(password="$argon2id$reset"))

    PendingTokenRefreshListener()(event)

    assert event.is_user_changed()


@pytest.mark.parametrize("seeded", [True, False], ids=["changed", "unchanged"])
def test_a_token_that_wraps_no_first_factor_token_keeps_its_verdict(seeded: bool) -> None:
    """Only a pending token is weighed again; any other keeps what was decided."""
    user = _Account()
    event = CheckRefreshedUserEvent(a_first_factor_token(user), user, user, seeded)

    PendingTokenRefreshListener()(event)

    assert event.is_user_changed() is seeded


@pytest.mark.anyio
async def test_a_listener_running_after_it_keeps_the_verdict_it_gave_a_reason_for() -> None:
    """It runs first, so a later listener's own reason is never undone by it."""
    ended = AuthenticationError("The provider ended the session.")

    def end_the_session(event: CheckRefreshedUserEvent) -> None:
        event.set_user_changed(changed=True, exception=ended)

    dispatcher = EventDispatcher()
    dispatcher.add_listener(CheckRefreshedUserEvent, end_the_session)
    dispatcher.add_listener(CheckRefreshedUserEvent, PendingTokenRefreshListener(), PRIORITY)
    original = _Account()

    event = await dispatcher.dispatch(_check(_pending(original), original, _Account()))

    assert event.is_user_changed()
    assert event.get_exception() is ended

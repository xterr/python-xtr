"""Keeping a pending sign-in signed in while its user is reloaded between requests."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final

from xtr_security_http.firewall.user_changed import has_user_changed

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)

if TYPE_CHECKING:
    from xtr_security_http.event.check_refreshed_user_event import CheckRefreshedUserEvent

__all__ = ["PRIORITY", "PendingTokenRefreshListener"]

#: The priority the listener runs at on the refreshed-user check: above the
#: default every other listener of the check runs at, so each of them starts
#: from the corrected verdict, and the verdict one of them gives a reason of
#: its own for is never undone by this one.
PRIORITY: Final = 256


@final
class PendingTokenRefreshListener:
    """Weighs a reloaded user against the token a pending sign-in wraps.

    On every request of a stateful firewall the context listener reloads the
    session token's user, and the built-in comparison decides whether the
    reload is another user: a password changed, a role granted or withdrawn,
    another identifier. The roles it compares against are the token's own, and
    a pending token holds none — so for any user with a role, the comparison
    reads every pending sign-in as a changed user, and the request after the
    first factor would log it out.

    This listener compares again, against the wrapped token — whose roles the
    first factor fixed, and which the sign-in ends with — and replaces the
    verdict the check was seeded with. A user who really changed — a password
    reset, a role withdrawn while the step was pending — is still logged out.
    Any other token keeps the verdict it was given.

    It never reads a pending token without its wrapped token: a session whose
    wrapped token cannot be rebuilt holds no pending token at all, and a
    request reading it goes on signed out.

    A plain callable, which the wiring registers at :data:`PRIORITY` on the
    dispatcher the check is announced on — the context listener's, the main
    one: the check does not reach a firewall's own dispatcher.
    """

    __slots__ = ()

    def __call__(self, event: CheckRefreshedUserEvent) -> None:
        """Replace the verdict on a pending token with the one its wrapped token gives."""
        token = event.get_token()
        if not isinstance(token, TwoFactorTokenInterface):
            return
        event.set_user_changed(
            has_user_changed(
                token.get_authenticated_token(),
                event.get_original_user(),
                event.get_refreshed_user(),
            ),
        )

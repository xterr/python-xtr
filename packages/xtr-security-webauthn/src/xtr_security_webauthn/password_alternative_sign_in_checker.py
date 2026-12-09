"""A user can sign in without passkeys when they hold a password."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.user import PasswordAuthenticatedUserInterface

from xtr_security_webauthn.alternative_sign_in_checker_interface import (
    AlternativeSignInCheckerInterface,
)

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["PasswordAlternativeSignInChecker"]


@final
class PasswordAlternativeSignInChecker(AlternativeSignInCheckerInterface):
    """Answers that a user signs in without passkeys when they hold a password.

    The user is the one the firewall reloaded for the request, so a password
    set or cleared since the sign-in counts. A user of no password kind, or
    one holding an empty password, has no other way in that this can see.
    """

    __slots__ = ()

    @override
    async def can_sign_in_without_passkeys(self, user: UserInterface, realm: str) -> bool:
        """Tell whether ``user`` holds a password: the realm makes no difference to it."""
        del realm
        return isinstance(user, PasswordAuthenticatedUserInterface) and bool(user.get_password())

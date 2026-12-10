"""What tells whether a user can still sign in once their last passkey is gone."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["AlternativeSignInCheckerInterface"]


@runtime_checkable
class AlternativeSignInCheckerInterface(Protocol):
    """Tells whether a user signs in some other way than with a passkey.

    Asked before a user removes their last passkey: a user left with no way in
    is refused the removal. The default answers whether the user holds a
    password; an application whose users sign in otherwise — a login link, an
    identity provider — replaces it with one that knows.
    """

    async def can_sign_in_without_passkeys(self, user: UserInterface, realm: str) -> bool:
        """Tell whether ``user`` can sign in to ``realm`` once their passkeys are gone."""
        ...

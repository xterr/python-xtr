"""A sign-in still in progress, and the trust resolver that tells it from a signed-in end-user.

The provider classifies the firewall's token through the application's trust
resolver alone: signed in is fully authenticated or remembered, and
authenticated short of both is a sign-in with a step still to take — a second
factor, say. Whatever keeps such a sign-in keeps a token of its own and
decorates the resolver to answer for it; these two stand in for both, in the
unit tests and in the deployment whose end-user ``carol`` has a second step to
take. They are fakes, not mocks — the token is kept in a session like any
other, and the resolver answers from the token it is handed — and
``test_sign_in_in_progress.py`` beside them proves they keep the contract they
stand in for.
"""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final, override

from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken

if TYPE_CHECKING:
    from collections.abc import Callable, Mapping

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["SecondStepTrustResolver", "SignInInProgressToken"]


@final
class SignInInProgressToken(UsernamePasswordToken):
    """The token of a sign-in whose password is proven and whose second step is still to come.

    A password token in every other respect, kept in a session as one, so the
    end-user holding it is still holding it on the next request.
    """

    __slots__ = ()

    @classmethod
    @override
    def from_session(
        cls,
        state: Mapping[str, object],
        user: UserInterface | None,
        decode_token: Callable[[object], TokenInterface | None],
    ) -> Self:
        """Rebuild the token a session kept, as the password token it extends does."""
        return super().from_session(state, user, decode_token)


@final
class SecondStepTrustResolver(AuthenticationTrustResolver):
    """Answers that a sign-in still in progress is authenticated, and nothing more.

    The override the base resolver names for a token it does not know:
    a :class:`SignInInProgressToken` is not full-fledged, so it is never recent
    either, and it is not remembered. Every other token is answered as the
    base resolver answers it.
    """

    __slots__ = ()

    @override
    def is_full_fledged(self, token: TokenInterface | None = None) -> bool:
        """Tell whether ``token`` is fully authenticated: never while its second step is to come."""
        return not isinstance(token, SignInInProgressToken) and super().is_full_fledged(token)

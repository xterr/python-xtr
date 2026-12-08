"""Starting a second step only after a first factor of the kinds that ask for one."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_http.authenticator.token.post_authentication_token import (
    PostAuthenticationToken,
)

from .two_factor_condition_interface import TwoFactorConditionInterface

if TYPE_CHECKING:
    from collections.abc import Collection

    from xtr_security_core.authentication.token.token_interface import TokenInterface

    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["AuthenticatedTokenCondition"]


@final
class AuthenticatedTokenCondition(TwoFactorConditionInterface):
    """Asks for a second step only after a first factor whose token is of a kind listed.

    A sign-in by password, or by any other authenticator proving the user at
    the door, creates a token of a listed kind. A remembered sign-in does
    not: its cookie is only set once the second step is done, so asking again
    on every remembered visit would defeat it. Nor does an identity the
    server vouched for.

    The token's own class must be listed, a subclass of a listed class is
    not: the tokens a bearer credential proves — an OAuth2 access token's, a
    self-issued JWT's — derive from the post-authentication token, and a
    request carrying one comes from an API client, which no code form can
    answer. An application whose own interactive authenticator creates a
    subclass lists that class, or its users sign in on the first factor
    alone.
    """

    #: The tokens a second step follows unless an application lists others: the
    #: one a password creates, and the one every other interactive
    #: authenticator does.
    DEFAULT_SECURITY_TOKENS: Final[tuple[type[TokenInterface], ...]] = (
        UsernamePasswordToken,
        PostAuthenticationToken,
    )

    __slots__ = ("_security_tokens",)

    def __init__(
        self,
        security_tokens: Collection[type[TokenInterface]] = DEFAULT_SECURITY_TOKENS,
    ) -> None:
        """Record the kinds of token a second step follows.

        Args:
            security_tokens: The token classes a first factor creates when a
                second step should follow it.
        """
        self._security_tokens = frozenset(security_tokens)

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        """Tell whether the first factor's token is of a kind a second step follows."""
        return type(context.get_token()) in self._security_tokens

"""The guard weighing a change of a user's factors by the sign-in's recency alone."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from .factor_change_guard_interface import FactorChangeGuardInterface
from .factor_change_standing import FactorChangeStanding

if TYPE_CHECKING:
    from xtr_security_core.authentication.authentication_trust_resolver_interface import (
        AuthenticationTrustResolverInterface,
    )
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["RecencyFactorChangeGuard"]


@final
class RecencyFactorChangeGuard(FactorChangeGuardInterface):
    """Lets a recent sign-in change the factors, and sends any other to sign in again.

    The fallback of an application where nothing knows of a second factor: it
    never answers :attr:`~FactorChangeStanding.SECOND_FACTOR_REQUIRED`, and the
    realm does not matter to it. Recency is the trust resolver's, so an
    application tightening what counts as recent tightens this too.
    """

    __slots__ = ("_trust_resolver",)

    def __init__(self, trust_resolver: AuthenticationTrustResolverInterface) -> None:
        """Weigh sign-ins by what ``trust_resolver`` calls recent."""
        self._trust_resolver = trust_resolver

    @override
    async def standing(
        self,
        token: TokenInterface,
        user: UserInterface,
        firewall_name: str,
        realm: str,
    ) -> FactorChangeStanding:
        """Let a recent sign-in change the factors; send any other to sign in again."""
        if self._trust_resolver.is_authenticated_recently(token):
            return FactorChangeStanding.RECENT
        return FactorChangeStanding.REAUTHENTICATION_REQUIRED

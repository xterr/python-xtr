"""Asking a user who says which second factor they prefer for that one first."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_two_factor.model.preferred_provider_interface import PreferredProviderInterface

from .two_factor_provider_decider_interface import TwoFactorProviderDeciderInterface

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
        TwoFactorTokenInterface,
    )
    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["TwoFactorProviderDecider"]


@final
class TwoFactorProviderDecider(TwoFactorProviderDeciderInterface):
    """Prefers the provider the user names, when the user's class names one.

    The preference is the user's own: a user class implementing
    :class:`~xtr_security_two_factor.model.preferred_provider_interface.PreferredProviderInterface`
    names it, and any other user is asked in the order the providers were
    registered.
    """

    __slots__ = ()

    @override
    async def get_preferred_two_factor_provider(
        self,
        active_providers: Sequence[str],
        token: TwoFactorTokenInterface,
        context: AuthenticationContextInterface,
    ) -> str | None:
        """Return the provider the user prefers, or ``None`` when the user names none."""
        del active_providers, token
        user = context.get_user()
        if isinstance(user, PreferredProviderInterface):
            return user.get_preferred_two_factor_provider()
        return None

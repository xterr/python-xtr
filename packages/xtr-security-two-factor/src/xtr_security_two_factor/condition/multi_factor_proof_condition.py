"""Skipping the second step after a first factor that already proved several."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_http.authenticator.passport.badge.authentication_method_badge import (
    AuthenticationMethodBadge,
)

from .two_factor_condition_interface import TwoFactorConditionInterface

if TYPE_CHECKING:
    from xtr_security_two_factor.authentication_context_interface import (
        AuthenticationContextInterface,
    )

__all__ = ["MultiFactorProofCondition"]


@final
class MultiFactorProofCondition(TwoFactorConditionInterface):
    """Skips the second step when the first factor stated it proved several factors.

    A passkey that checked the user's fingerprint or PIN proves something
    held and something known or inherent at once, and its authenticator says
    so: the method badge on the passport states ``mfa``. Asking that user for a
    code on top proves nothing more. Any other first factor — a password,
    whose badge states ``pwd``, or one stating no method at all — goes through
    its second step.
    """

    __slots__ = ()

    @override
    async def should_perform_two_factor_authentication(
        self,
        context: AuthenticationContextInterface,
    ) -> bool:
        """Tell whether the first factor's passport states no proof of several factors."""
        badge = context.get_passport().get_badge(AuthenticationMethodBadge)
        return badge is None or AuthenticationMethod.MULTIPLE_FACTORS not in badge.get_methods()

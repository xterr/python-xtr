"""The guard telling from the second step whether a finished sign-in may change its factors."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_http.authentication.factor_change_guard_interface import (
    FactorChangeGuardInterface,
)
from xtr_security_http.authentication.factor_change_standing import FactorChangeStanding

from xtr_security_two_factor.authentication.token.two_factor_token_attributes import (
    TwoFactorTokenAttributes,
)

if TYPE_CHECKING:
    from collections.abc import Collection

    from xtr_dependency_injection import ServiceLocator
    from xtr_security_core.authentication.authentication_trust_resolver_interface import (
        AuthenticationTrustResolverInterface,
    )
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

    from ._enrolled_factors import EnrolledFactors

__all__ = ["TwoFactorChangeGuard"]


@final
class TwoFactorChangeGuard(FactorChangeGuardInterface):
    """Lets a sign-in change the factors only once it proved the second factor the user holds.

    What the application's
    :class:`~xtr_security_http.authentication.FactorChangeGuardInterface`
    resolves to while the bundle is active, so every package managing factors —
    the step's enrolment routes, passkeys — weighs a sign-in by the same rule:

    1. a sign-in that proved no second factor and carries no trusted-browser
       mark, while the user holds a factor in the realm asked about, is
       :attr:`~FactorChangeStanding.SECOND_FACTOR_REQUIRED` — whether or not
       the firewall serving the request runs the step: a session that skipped
       it for an allowed address, or one made on a firewall without it on the
       same realm, must not change what the step protects. Signing in again
       would skip the step again, so it is told so rather than sent back;
    2. a sign-in the trust resolver finds not recent — past its window, or
       one a trusted browser let past the step — is
       :attr:`~FactorChangeStanding.REAUTHENTICATION_REQUIRED`;
    3. any other is :attr:`~FactorChangeStanding.RECENT`.

    What a user enrolled is read through a locator, the first time a sign-in
    proving no second factor is weighed: a deployment that keeps no factors
    anywhere yet builds nothing until then, and a store refusing to be built
    names its setting at that moment.
    """

    __slots__ = ("_enrolled_factors", "_second_factor_methods", "_trust_resolver")

    def __init__(
        self,
        trust_resolver: AuthenticationTrustResolverInterface,
        enrolled_factors: ServiceLocator[EnrolledFactors],
        *,
        second_factor_methods: Collection[str],
    ) -> None:
        """Weigh sign-ins by ``trust_resolver`` and what the user enrolled.

        Args:
            trust_resolver: Tells a recent sign-in.
            enrolled_factors: Holds the reader of what a user enrolled.
            second_factor_methods: The methods a proof of the second factor is
                recorded under — the ones the step's providers record.
        """
        self._trust_resolver = trust_resolver
        self._enrolled_factors = enrolled_factors
        self._second_factor_methods = frozenset(second_factor_methods)

    @override
    async def standing(
        self,
        token: TokenInterface,
        user: UserInterface,
        firewall_name: str,
        realm: str,
    ) -> FactorChangeStanding:
        """Tell whether the finished sign-in ``token`` may change the factors held in ``realm``."""
        proofs = token.get_authentication_proofs()
        proven = any(method in proofs for method in self._second_factor_methods)
        if not proven and not token.has_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE):
            factors = await self._enrolled_factors.get(None)
            if await factors.holds_a_factor(realm, user.get_user_identifier()):
                return FactorChangeStanding.SECOND_FACTOR_REQUIRED
        if not self._trust_resolver.is_authenticated_recently(token):
            return FactorChangeStanding.REAUTHENTICATION_REQUIRED
        return FactorChangeStanding.RECENT

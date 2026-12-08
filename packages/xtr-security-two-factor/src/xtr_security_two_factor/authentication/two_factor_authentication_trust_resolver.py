"""The trust resolver that knows a sign-in halfway through is not a finished one."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.token.abstract_token import AbstractToken

from .token.two_factor_token_attributes import TwoFactorTokenAttributes
from .token.two_factor_token_interface import TwoFactorTokenInterface

if TYPE_CHECKING:
    from collections.abc import Callable, Collection, Mapping, Sequence

    from xtr_security_core.authentication.authentication_trust_resolver_interface import (
        AuthenticationTrustResolverInterface,
    )
    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.user.user_interface import UserInterface

__all__ = ["TwoFactorAuthenticationTrustResolver"]


@final
class TwoFactorAuthenticationTrustResolver(AuthenticationTrustResolver):
    """Answers for a pending sign-in, and leaves every other token to the resolver it decorates.

    A pending token carries the user the first factor authenticated, so it is
    authenticated: ``IS_AUTHENTICATED`` is granted it, and a ``CurrentUser()``
    parameter sees its user, on every path a pending sign-in reaches — the
    second step's own, and those open to anyone. It is never remembered, never
    fully authenticated and never recent, so nothing asking for a finished
    sign-in — ``IS_AUTHENTICATED_FULLY``, a recent authentication, or a role,
    of which a pending token holds none — is granted before the second factor
    is proven. Every other token is the decorated resolver's to answer for.

    With ``recency_requires_second_factor``, a sign-in a second factor stands
    behind is recent only while a proof of that factor is: a password entered
    again proves the first factor, not the second. The second factor's proofs
    are weighed by the decorated resolver itself, alone, so its windows and
    its clock measure them as they measure every other proof. A sign-in no
    second factor stands behind — no proof of one among its proofs — is as
    recent as the decorated resolver says; but one whose second step a
    trusted browser skipped
    (:attr:`~xtr_security_two_factor.authentication.token.TwoFactorTokenAttributes.TRUSTED_DEVICE`)
    has a second factor standing behind it that this sign-in never proved,
    and is recent only once a proof of it is. A sign-in an allowed address
    let past the step carries no such mark — whether its user holds a factor
    at all is not known here — so it is as recent as its first factor: a
    route that must not be reached that way checks what the user enrolled,
    as the step's enrolment routes do.

    The container decorates the resolver it registers with this one, so the
    authenticated voter, the firewall's listeners and every other reader of
    the trust resolver read a pending token through it.

    A decorator that derives from the core resolver it decorates, because the
    container registers a decoration under the class of what it decorates and
    holds a decoration to be one of that class. Nothing of the core resolver
    is used but its type: every answer is this one's, or the decorated
    resolver's.
    """

    __slots__ = (
        "_authentication_trust_resolver",
        "_recency_requires_second_factor",
        "_second_factor_methods",
    )

    def __init__(
        self,
        authentication_trust_resolver: AuthenticationTrustResolverInterface,
        *,
        recency_requires_second_factor: bool = False,
        second_factor_methods: Collection[str] = (AuthenticationMethod.ONE_TIME_PASSWORD,),
    ) -> None:
        """Decorate ``authentication_trust_resolver``.

        Args:
            authentication_trust_resolver: The resolver answering for every
                token that is not pending.
            recency_requires_second_factor: Whether a sign-in a second factor
                stands behind is recent only while that factor's proof is.
            second_factor_methods: The methods a proof of the second factor is
                recorded under — the ones the second step's providers name. A
                one-time password unless told otherwise: every provider the
                package ships records one.
        """
        # The core resolver's own windows and clock answer nothing here: every
        # question goes to the decorated resolver. Built all the same, so the
        # resolver this one derives from is never half made.
        super().__init__()
        self._authentication_trust_resolver = authentication_trust_resolver
        self._recency_requires_second_factor = recency_requires_second_factor
        self._second_factor_methods = frozenset(second_factor_methods)

    @override
    def is_authenticated(self, token: TokenInterface | None = None) -> bool:
        """Tell whether ``token`` carries a user; a pending one carries the first factor's."""
        return self._authentication_trust_resolver.is_authenticated(token)

    @override
    def is_remember_me(self, token: TokenInterface | None = None) -> bool:
        """Tell whether ``token`` is a remembered sign-in; a pending one never is."""
        if isinstance(token, TwoFactorTokenInterface):
            return False
        return self._authentication_trust_resolver.is_remember_me(token)

    @override
    def is_full_fledged(self, token: TokenInterface | None = None) -> bool:
        """Tell whether ``token`` is fully authenticated; a pending one never is."""
        if isinstance(token, TwoFactorTokenInterface):
            return False
        return self._authentication_trust_resolver.is_full_fledged(token)

    @override
    def is_authenticated_recently(self, token: TokenInterface | None = None) -> bool:
        """Tell whether ``token`` authenticated recently enough for a sensitive action.

        A pending one never did.
        """
        return self._is_recent(token, self._authentication_trust_resolver.is_authenticated_recently)

    @override
    def is_authenticated_very_recently(self, token: TokenInterface | None = None) -> bool:
        """Tell whether ``token`` authenticated recently enough for the most sensitive actions.

        A pending one never did.
        """
        return self._is_recent(
            token,
            self._authentication_trust_resolver.is_authenticated_very_recently,
        )

    def _is_recent(
        self,
        token: TokenInterface | None,
        recent: Callable[[TokenInterface | None], bool],
    ) -> bool:
        """Tell whether ``recent`` holds of ``token``, and of its second factor when that counts."""
        if isinstance(token, TwoFactorTokenInterface) or not recent(token):
            return False
        if token is None or not self._recency_requires_second_factor:
            return True
        second_factor_proofs = {
            method: proven_at
            for method, proven_at in token.get_authentication_proofs().items()
            if method in self._second_factor_methods
        }
        user = token.get_user()
        if user is None:
            return True
        if not second_factor_proofs:
            return not token.has_attribute(TwoFactorTokenAttributes.TRUSTED_DEVICE)
        return recent(_SecondFactorProofs(user, token.get_role_names(), second_factor_proofs))


@final
class _SecondFactorProofs(AbstractToken):
    """A sign-in's user and roles, carrying the proofs of its second factor alone.

    What the decorated resolver is asked about to tell whether the second
    factor itself was proven recently: the newest proof it measures is then
    the second factor's, in its own windows, by its own clock.
    """

    __slots__ = ()

    def __init__(
        self,
        user: UserInterface,
        roles: Sequence[str],
        proofs: Mapping[str, int],
    ) -> None:
        """Carry ``user`` with ``roles``, and ``proofs`` alone."""
        super().__init__(roles)
        self.set_user(user)
        self.set_authentication_proofs(proofs)

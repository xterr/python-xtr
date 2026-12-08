"""The voter granting a pending sign-in the paths of its own second step."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_core.authorization.voter.access import Access
from xtr_security_core.authorization.voter.cacheable_voter_interface import (
    CacheableVoterInterface,
)

from xtr_security_two_factor.authentication.token.two_factor_token_interface import (
    TwoFactorTokenInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.authorization.voter.vote import Vote

__all__ = ["TwoFactorInProgressVoter"]


@final
class TwoFactorInProgressVoter(CacheableVoterInterface):
    """Grants ``IS_AUTHENTICATED_2FA_IN_PROGRESS`` to a sign-in whose second step is pending.

    The attribute an application puts on the paths the second step itself
    needs — the code form, the path the code is checked on — so a pending
    sign-in reaches them while every other path waits for the second factor.
    Granted to a pending token alone: a sign-in that finished, or never
    started, has no second step in progress, so the voter abstains, and no
    other voter grants the attribute.

    It grants nothing else. ``PUBLIC_ACCESS`` is granted to every token — a
    pending one too — by the authenticated voter, and anything more is what
    the second factor is for.

    A voter by inheritance, not only by shape: the security bundle collects
    the services whose class derives from the voter contract.
    """

    #: The attribute of the paths a pending sign-in may reach: the second
    #: step's own.
    IS_AUTHENTICATED_2FA_IN_PROGRESS: Final[str] = "IS_AUTHENTICATED_2FA_IN_PROGRESS"

    __slots__ = ()

    @override
    async def vote(
        self,
        token: TokenInterface,
        subject: object,
        attributes: Sequence[object],
        vote: Vote | None = None,
    ) -> Access:
        """Grant the attribute to a pending token; abstain on anything else."""
        del subject
        if not isinstance(token, TwoFactorTokenInterface):
            return Access.ABSTAIN
        if self.IS_AUTHENTICATED_2FA_IN_PROGRESS not in attributes:
            return Access.ABSTAIN
        if vote is not None:
            vote.add_reason("A two-factor sign-in is in progress.")
        return Access.GRANTED

    @override
    def supports_attribute(self, attribute: str) -> bool:
        """Tell whether ``attribute`` is the one this voter grants."""
        return attribute == self.IS_AUTHENTICATED_2FA_IN_PROGRESS

    @override
    def supports_type(self, subject_type: str) -> bool:
        """Vote on any subject: a step in progress is read from the token alone."""
        del subject_type
        return True

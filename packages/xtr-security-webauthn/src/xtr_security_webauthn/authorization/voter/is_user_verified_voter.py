"""The voter granting IS_USER_VERIFIED to a passkey sign-in that verified its user."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final, final, override

from xtr_security_core.authorization.voter.cacheable_voter_interface import (
    CacheableVoterInterface,
)

from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)

from ._token_flag import flag_vote

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.authorization.voter.access import Access
    from xtr_security_core.authorization.voter.vote import Vote

__all__ = ["IsUserVerifiedVoter"]


@final
class IsUserVerifiedVoter(CacheableVoterInterface):
    """Grants ``IS_USER_VERIFIED`` to a passkey sign-in whose authenticator verified its user.

    Read from the mark the sign-in left on its token, so it holds for the
    session the passkey started. A voter by inheritance, not only by shape:
    the security bundle collects the services whose class derives from the
    voter contract.
    """

    IS_USER_VERIFIED: Final[str] = "IS_USER_VERIFIED"
    """The attribute this voter grants."""

    __slots__ = ()

    @override
    async def vote(
        self,
        token: TokenInterface,
        subject: object,
        attributes: Sequence[object],
        vote: Vote | None = None,
    ) -> Access:
        """Grant the attribute when the token says so, deny it when not; abstain on others."""
        del subject
        return flag_vote(
            token,
            attributes,
            attribute=self.IS_USER_VERIFIED,
            flag=WebauthnTokenAttributes.USER_VERIFIED,
            vote=vote,
        )

    @override
    def supports_attribute(self, attribute: str) -> bool:
        """Tell whether ``attribute`` is the one this voter grants."""
        return attribute == self.IS_USER_VERIFIED

    @override
    def supports_type(self, subject_type: str) -> bool:
        """Vote on any subject: the answer is read from the token alone."""
        del subject_type
        return True

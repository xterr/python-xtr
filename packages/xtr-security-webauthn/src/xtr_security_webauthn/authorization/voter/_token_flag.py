"""A vote on one flag a passkey sign-in left on its token."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_core.authorization.voter.access import Access

if TYPE_CHECKING:
    from collections.abc import Sequence

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_core.authorization.voter.vote import Vote

__all__ = ["flag_vote"]


def flag_vote(
    token: TokenInterface,
    attributes: Sequence[object],
    *,
    attribute: str,
    flag: str,
    vote: Vote | None,
) -> Access:
    """Grant ``attribute`` when the token's ``flag`` is set, deny it otherwise.

    Abstains when ``attribute`` is not asked. A token carrying no flag — a
    password sign-in, a remembered one, a second step pending — is denied: it
    proved nothing about the user's presence or verification.
    """
    if attribute not in attributes:
        return Access.ABSTAIN
    if token.get_attributes().get(flag) is True:
        if vote is not None:
            vote.add_reason(f"The passkey sign-in set {flag}.")
        return Access.GRANTED
    if vote is not None:
        vote.add_reason(f"The sign-in did not set {flag}.")
    return Access.DENIED

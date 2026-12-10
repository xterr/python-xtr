"""A vote on one flag a passkey sign-in left on its token."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_core.authorization.voter.access import Access
from xtr_security_core.authorization.voter.vote import Vote

from tests.unit.authorization.voter._tokens import a_passkey_token, a_password_token
from xtr_security_webauthn.authentication.token.webauthn_token_attributes import (
    WebauthnTokenAttributes,
)
from xtr_security_webauthn.authorization.voter._token_flag import flag_vote

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface

_ATTRIBUTE = "IS_USER_VERIFIED"
_FLAG = WebauthnTokenAttributes.USER_VERIFIED


def _voted(token: TokenInterface, asked: str = _ATTRIBUTE, vote: Vote | None = None) -> Access:
    return flag_vote(token, [asked], attribute=_ATTRIBUTE, flag=_FLAG, vote=vote)


def test_a_token_with_the_flag_set_is_granted() -> None:
    assert _voted(a_passkey_token()) is Access.GRANTED


def test_a_token_with_the_flag_unset_is_denied() -> None:
    assert _voted(a_passkey_token(verified=False)) is Access.DENIED


def test_a_token_carrying_no_flag_is_denied() -> None:
    assert _voted(a_password_token()) is Access.DENIED


def test_a_flag_set_to_a_truthy_value_other_than_true_is_denied() -> None:
    token = a_password_token()
    token.set_attribute(_FLAG, "yes")

    assert _voted(token) is Access.DENIED


def test_a_vote_on_another_attribute_is_abstained_from_with_no_reason() -> None:
    vote = Vote()

    access = _voted(a_passkey_token(), "ROLE_USER", vote)

    assert (access, vote.reasons) == (Access.ABSTAIN, [])


def test_a_grant_tells_its_reason() -> None:
    vote = Vote()

    _ = _voted(a_passkey_token(), vote=vote)

    assert vote.reasons == [f"The passkey sign-in set {_FLAG}."]


def test_a_denial_tells_its_reason() -> None:
    vote = Vote()

    _ = _voted(a_password_token(), vote=vote)

    assert vote.reasons == [f"The sign-in did not set {_FLAG}."]

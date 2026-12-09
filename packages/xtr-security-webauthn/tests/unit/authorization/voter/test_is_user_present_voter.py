"""The voter granting IS_USER_PRESENT to a passkey sign-in that tested the user's presence."""

from __future__ import annotations

import pytest
from xtr_security_core.authorization.voter.access import Access
from xtr_security_core.authorization.voter.cacheable_voter_interface import (
    CacheableVoterInterface,
)

from tests.unit.authorization.voter._tokens import a_passkey_token, a_password_token
from xtr_security_webauthn.authorization.voter.is_user_present_voter import IsUserPresentVoter

pytestmark = pytest.mark.anyio

_ASKED = [IsUserPresentVoter.IS_USER_PRESENT]


async def test_a_sign_in_that_tested_presence_is_granted() -> None:
    assert await IsUserPresentVoter().vote(a_passkey_token(), None, _ASKED) is Access.GRANTED


async def test_a_sign_in_that_did_not_is_denied() -> None:
    token = a_passkey_token(present=False)

    assert await IsUserPresentVoter().vote(token, None, _ASKED) is Access.DENIED


async def test_a_sign_in_of_another_kind_is_denied() -> None:
    assert await IsUserPresentVoter().vote(a_password_token(), None, _ASKED) is Access.DENIED


async def test_another_attribute_is_left_to_other_voters() -> None:
    assert await IsUserPresentVoter().vote(a_passkey_token(), None, ["ROLE_USER"]) is Access.ABSTAIN


def test_it_supports_its_own_attribute_on_any_subject() -> None:
    voter = IsUserPresentVoter()

    assert voter.supports_attribute("IS_USER_PRESENT")
    assert not voter.supports_attribute("IS_USER_VERIFIED")
    assert voter.supports_type("object")


def test_it_is_a_cacheable_voter_by_inheritance() -> None:
    assert CacheableVoterInterface in IsUserPresentVoter.__mro__

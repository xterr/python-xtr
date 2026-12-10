"""The voter granting IS_USER_VERIFIED to a passkey sign-in that verified its user."""

from __future__ import annotations

import pytest
from xtr_security_core.authorization.voter.access import Access
from xtr_security_core.authorization.voter.cacheable_voter_interface import (
    CacheableVoterInterface,
)

from tests.unit.authorization.voter._tokens import a_passkey_token, a_password_token
from xtr_security_webauthn.authorization.voter.is_user_verified_voter import IsUserVerifiedVoter

pytestmark = pytest.mark.anyio

_ASKED = [IsUserVerifiedVoter.IS_USER_VERIFIED]


async def test_a_user_verified_sign_in_is_granted() -> None:
    assert await IsUserVerifiedVoter().vote(a_passkey_token(), None, _ASKED) is Access.GRANTED


async def test_a_presence_only_sign_in_is_denied() -> None:
    token = a_passkey_token(verified=False)

    assert await IsUserVerifiedVoter().vote(token, None, _ASKED) is Access.DENIED


async def test_a_sign_in_of_another_kind_is_denied() -> None:
    assert await IsUserVerifiedVoter().vote(a_password_token(), None, _ASKED) is Access.DENIED


async def test_another_attribute_is_left_to_other_voters() -> None:
    voted = await IsUserVerifiedVoter().vote(a_passkey_token(), None, ["ROLE_USER"])

    assert voted is Access.ABSTAIN


def test_it_supports_its_own_attribute_on_any_subject() -> None:
    voter = IsUserVerifiedVoter()

    assert voter.supports_attribute("IS_USER_VERIFIED")
    assert not voter.supports_attribute("IS_USER_PRESENT")
    assert voter.supports_type("object")


def test_it_is_a_cacheable_voter_by_inheritance() -> None:
    assert CacheableVoterInterface in IsUserVerifiedVoter.__mro__

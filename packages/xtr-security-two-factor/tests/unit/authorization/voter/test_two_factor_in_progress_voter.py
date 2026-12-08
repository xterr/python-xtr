"""The voter granting a pending sign-in the paths of its own second step."""

from __future__ import annotations

import pytest
from xtr_security_core.authentication.token.null_token import NullToken
from xtr_security_core.authorization.voter.access import Access
from xtr_security_core.authorization.voter.vote import Vote
from xtr_security_core.authorization.voter.voter_interface import VoterInterface

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authorization.voter.two_factor_in_progress_voter import (
    TwoFactorInProgressVoter,
)

pytestmark = pytest.mark.anyio

_IN_PROGRESS = "IS_AUTHENTICATED_2FA_IN_PROGRESS"


def _pending() -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)


async def test_a_pending_sign_in_is_granted_its_second_step() -> None:
    assert await TwoFactorInProgressVoter().vote(_pending(), None, [_IN_PROGRESS]) is Access.GRANTED


async def test_the_grant_says_why() -> None:
    vote = Vote()

    _ = await TwoFactorInProgressVoter().vote(_pending(), None, [_IN_PROGRESS], vote)

    assert vote.reasons == ["A two-factor sign-in is in progress."]


async def test_a_pending_sign_in_is_granted_it_among_other_attributes() -> None:
    access = await TwoFactorInProgressVoter().vote(_pending(), None, ["ROLE_USER", _IN_PROGRESS])

    assert access is Access.GRANTED


async def test_a_finished_sign_in_has_no_second_step_in_progress() -> None:
    access = await TwoFactorInProgressVoter().vote(a_first_factor_token(), None, [_IN_PROGRESS])

    assert access is Access.ABSTAIN


async def test_nobody_has_a_second_step_in_progress() -> None:
    access = await TwoFactorInProgressVoter().vote(NullToken(), None, [_IN_PROGRESS])

    assert access is Access.ABSTAIN


@pytest.mark.parametrize(
    "attribute",
    ["IS_AUTHENTICATED_FULLY", "IS_AUTHENTICATED", "PUBLIC_ACCESS", "ROLE_USER"],
)
async def test_it_grants_a_pending_sign_in_nothing_but_its_own_attribute(attribute: str) -> None:
    assert await TwoFactorInProgressVoter().vote(_pending(), None, [attribute]) is Access.ABSTAIN


def test_the_attribute_is_named_for_a_second_step_in_progress() -> None:
    assert TwoFactorInProgressVoter.IS_AUTHENTICATED_2FA_IN_PROGRESS == _IN_PROGRESS


def test_it_votes_on_its_own_attribute_alone() -> None:
    voter = TwoFactorInProgressVoter()

    assert voter.supports_attribute(_IN_PROGRESS)
    assert not voter.supports_attribute("IS_AUTHENTICATED")


def test_it_votes_whatever_the_subject() -> None:
    assert TwoFactorInProgressVoter().supports_type("builtins.object")


def test_it_is_a_voter_by_inheritance_so_the_security_bundle_collects_it() -> None:
    assert VoterInterface in TwoFactorInProgressVoter.__mro__

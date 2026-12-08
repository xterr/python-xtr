"""Where the end-user stands, read off the firewall's token through the trust resolver."""

from __future__ import annotations

from typing import Final

from xtr_security_core.authentication.authentication_trust_resolver import (
    AuthenticationTrustResolver,
)
from xtr_security_core.authentication.token.null_token import NullToken
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.user.in_memory_user import InMemoryUser

from tests.support.sign_in_in_progress import SecondStepTrustResolver, SignInInProgressToken
from xtr_security_openid_connect_server._sign_in_standing import (
    SignInStanding,
    sign_in_standing_of,
)

_ALICE: Final = InMemoryUser("alice", roles=["ROLE_USER"])


def test_nobody_is_behind_no_token() -> None:
    assert sign_in_standing_of(SecondStepTrustResolver(), None) is SignInStanding.NOBODY


def test_nobody_is_behind_a_token_carrying_no_user() -> None:
    assert sign_in_standing_of(SecondStepTrustResolver(), NullToken()) is SignInStanding.NOBODY


def test_a_fully_authenticated_end_user_is_signed_in() -> None:
    token = UsernamePasswordToken(_ALICE, "main", ["ROLE_USER"])

    assert sign_in_standing_of(SecondStepTrustResolver(), token) is SignInStanding.SIGNED_IN


def test_a_remembered_end_user_is_signed_in() -> None:
    # Somebody, only of an unknown age: a remembered login proves nothing now.
    token = RememberMeToken(_ALICE, "main")

    assert sign_in_standing_of(SecondStepTrustResolver(), token) is SignInStanding.SIGNED_IN


def test_a_token_the_resolver_calls_authenticated_and_no_more_is_a_sign_in_in_progress() -> None:
    token = SignInInProgressToken(_ALICE, "main", ["ROLE_USER"])

    assert sign_in_standing_of(SecondStepTrustResolver(), token) is SignInStanding.IN_PROGRESS


def test_the_standing_is_the_resolvers_to_decide() -> None:
    # The base resolver knows no step beyond the first, so to it the same
    # token is a finished sign-in: nothing here inspects the token itself.
    token = SignInInProgressToken(_ALICE, "main", ["ROLE_USER"])

    assert sign_in_standing_of(AuthenticationTrustResolver(), token) is SignInStanding.SIGNED_IN

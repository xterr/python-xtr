"""The sign-in in progress and its trust resolver really keep the contract they stand in for.

A fake is only worth trusting while it behaves like the thing it replaces: the
resolver answers the trust resolver's contract, tells a sign-in still in
progress apart from a finished one and from a remembered one, and the token
comes back from a session as the class it went in as, with what it proved.
"""

from __future__ import annotations

from typing import Final

from xtr_security_core.authentication.authentication_trust_resolver_interface import (
    AuthenticationTrustResolverInterface,
)
from xtr_security_core.authentication.token.remember_me_token import RememberMeToken
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_http.session.session_token_serializer import SessionTokenSerializer

from tests.support.sign_in_in_progress import SecondStepTrustResolver, SignInInProgressToken
from tests.support.signing import FROZEN_NOW, make_clock

_CAROL: Final = InMemoryUser("carol", roles=["ROLE_USER"])
_PROVEN_AT: Final = int(FROZEN_NOW.timestamp())


def _in_progress() -> SignInInProgressToken:
    token = SignInInProgressToken(_CAROL, "main", ["ROLE_USER"])
    token.set_authentication_proofs({"pwd": _PROVEN_AT})
    return token


def _resolver() -> SecondStepTrustResolver:
    return SecondStepTrustResolver(clock=make_clock())


def test_the_resolver_satisfies_the_trust_resolver_contract() -> None:
    resolver: AuthenticationTrustResolverInterface = _resolver()

    assert isinstance(resolver, AuthenticationTrustResolverInterface)


def test_a_sign_in_in_progress_is_authenticated() -> None:
    assert _resolver().is_authenticated(_in_progress()) is True


def test_a_sign_in_in_progress_is_neither_full_fledged_nor_remembered() -> None:
    resolver = _resolver()

    assert resolver.is_full_fledged(_in_progress()) is False
    assert resolver.is_remember_me(_in_progress()) is False


def test_a_sign_in_in_progress_is_never_recent() -> None:
    # Its password was proven this very second, and that still signs nobody in.
    resolver = _resolver()

    assert resolver.is_authenticated_recently(_in_progress()) is False
    assert resolver.is_authenticated_very_recently(_in_progress()) is False


def test_a_finished_sign_in_is_full_fledged() -> None:
    token = UsernamePasswordToken(_CAROL, "main", ["ROLE_USER"])
    token.set_authentication_proofs({"pwd": _PROVEN_AT})

    assert _resolver().is_full_fledged(token) is True
    assert _resolver().is_authenticated_recently(token) is True


def test_a_remembered_login_is_remembered_and_nothing_more() -> None:
    token = RememberMeToken(_CAROL, "main")

    assert _resolver().is_remember_me(token) is True
    assert _resolver().is_full_fledged(token) is False


def test_nobody_is_not_authenticated() -> None:
    assert _resolver().is_authenticated(None) is False


def test_a_sign_in_in_progress_comes_back_from_a_session_as_it_went_in() -> None:
    serializer = SessionTokenSerializer()

    restored = serializer.decode(serializer.encode(_in_progress()))

    assert isinstance(restored, SignInInProgressToken)
    assert restored.get_user_identifier() == "carol"
    assert restored.get_firewall_name() == "main"
    assert restored.get_authentication_proofs() == {"pwd": _PROVEN_AT}

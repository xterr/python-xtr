"""When and how the end-user signed in, read off the firewall's token onto the sign-in request."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

import pytest
from xtr_security import Security
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage
from xtr_security_core.authentication.token.username_password_token import UsernamePasswordToken
from xtr_security_core.user.in_memory_user import InMemoryUser
from xtr_security_oauth2_server.event.authorization_request_resolve_event import (
    AuthorizationRequestResolveEvent,
)
from xtr_security_oauth2_server.model.client import Client
from xtr_security_oauth2_server_core.request_types.authorization_request import AuthorizationRequest

import xtr_security_openid_connect_server
from tests.support.sign_in_in_progress import SecondStepTrustResolver, SignInInProgressToken
from tests.support.signing import FROZEN_NOW, make_clock
from xtr_security_openid_connect_server.event_listener.auth_time_listener import (
    AUTH_TIME_LISTENER_PRIORITY,
    stamp_auth_time,
)
from xtr_security_openid_connect_server.re_authentication_demand import ReAuthenticationDemand
from xtr_security_openid_connect_server.request_types.open_id_authorization_request import (
    OpenIdAuthorizationRequest,
)

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_security_core.authentication.token.token_interface import TokenInterface
    from xtr_security_oauth2_server_core.request_types.authorization_request_interface import (
        AuthorizationRequestInterface,
    )

pytestmark = pytest.mark.anyio

_USER: Final = InMemoryUser("alice", roles=["ROLE_USER"])
_NOW: Final = int(FROZEN_NOW.timestamp())
_PASSWORD_PROOF: Final = _NOW - 60
_SECOND_FACTOR_PROOF: Final = _NOW
_AN_HOUR: Final = 3600


def _event(request: AuthorizationRequestInterface) -> AuthorizationRequestResolveEvent:
    """Return the consent event raised for ``request``, shown to the signed-in user."""
    client = Client("A client", "my-client", None)

    return AuthorizationRequestResolveEvent(request, (), client, _USER)


def _signed_in(proofs: Mapping[str, int]) -> TokenInterface:
    """Return the firewall token of an end-user signed in, proving ``proofs``."""
    token = UsernamePasswordToken(_USER, "main", ["ROLE_USER"])
    token.set_authentication_proofs(proofs)
    return token


def _security(token: TokenInterface | None) -> Security:
    """Return the facade over the firewall's ``token``, or over nobody for ``None``."""
    storage = TokenStorage()
    storage.set_token(token)

    return Security(storage, _NoDecision())


def _demand(asked_at: int | None) -> ReAuthenticationDemand:
    """Return the demand a request returning from a sign-in asked for at ``asked_at`` carries."""
    demand = ReAuthenticationDemand()
    if asked_at is not None:
        demand.set_asked_at(asked_at)
    return demand


async def _stamped(
    token: TokenInterface | None,
    max_age: int | None = None,
    demanded_at: int | None = None,
) -> OpenIdAuthorizationRequest:
    """Return a sign-in request asking for ``max_age``, once the listener read ``token`` onto it.

    With ``demanded_at``, the request returns from a fresh sign-in the client
    demanded at that moment.
    """
    request = OpenIdAuthorizationRequest()
    request.set_max_age(max_age)
    await stamp_auth_time(
        _event(request),
        _security(token),
        SecondStepTrustResolver(),
        make_clock(),
        _demand(demanded_at),
    )
    return request


async def test_the_newest_proof_is_when_the_end_user_signed_in() -> None:
    # A re-login adds a newer proof beside the older ones; the sign-in the
    # ID token reports is the latest of them.
    request = await _stamped(
        _signed_in({"pwd": _PASSWORD_PROOF, "otp": _SECOND_FACTOR_PROOF}),
    )

    assert request.get_auth_time() == _SECOND_FACTOR_PROOF


async def test_a_token_proving_nothing_leaves_when_and_how_unknown() -> None:
    # A remembered login proves no credential, so nothing says when one was shown.
    request = await _stamped(_signed_in({}))

    assert request.get_auth_time() is None
    assert request.get_amr() == ()


async def test_nobody_signed_in_leaves_when_and_how_unknown() -> None:
    request = await _stamped(None)

    assert request.get_auth_time() is None
    assert request.get_amr() == ()


async def test_a_sign_in_in_progress_leaves_when_and_how_unknown() -> None:
    # Its password is proven, but nobody is signed in until its second step
    # is taken: that proof is no sign-in an ID token may state.
    token = SignInInProgressToken(_USER, "main", ["ROLE_USER"])
    token.set_authentication_proofs({"pwd": _PASSWORD_PROOF})

    request = await _stamped(token)

    assert request.get_auth_time() is None
    assert request.get_amr() == ()


async def test_the_method_proven_is_the_one_stated() -> None:
    request = await _stamped(_signed_in({"pwd": _PASSWORD_PROOF}))

    assert request.get_amr() == ("pwd",)


async def test_the_methods_are_stated_sorted() -> None:
    request = await _stamped(_signed_in({"swk": _NOW, "hwk": _NOW, "otp": _NOW}))

    assert request.get_amr() == ("hwk", "otp", "swk")


async def test_the_unspecified_method_is_never_stated() -> None:
    # It names no method a client could read.
    request = await _stamped(_signed_in({"*": _PASSWORD_PROOF, "pwd": _PASSWORD_PROOF}))

    assert request.get_amr() == ("pwd",)


async def test_a_sign_in_proving_only_an_unspecified_method_states_none() -> None:
    request = await _stamped(_signed_in({"*": _PASSWORD_PROOF}))

    assert request.get_amr() == ()


async def test_factors_of_two_kinds_are_stated_as_several() -> None:
    request = await _stamped(
        _signed_in({"pwd": _PASSWORD_PROOF, "otp": _SECOND_FACTOR_PROOF}),
    )

    assert request.get_amr() == ("mfa", "otp", "pwd")


async def test_two_methods_of_one_kind_are_one_factor() -> None:
    # A password and a PIN are both something the end-user knows.
    request = await _stamped(_signed_in({"pwd": _NOW, "pin": _NOW}))

    assert request.get_amr() == ("pin", "pwd")


async def test_a_method_proving_no_factor_counts_for_none() -> None:
    request = await _stamped(_signed_in({"pwd": _NOW, "geo": _NOW}))

    assert request.get_amr() == ("geo", "pwd")


async def test_a_method_stating_several_factors_is_taken_at_its_word() -> None:
    # A passkey that checks who holds it proves more than one factor at once.
    request = await _stamped(_signed_in({"hwk": _NOW, "mfa": _NOW, "user": _NOW}))

    assert request.get_amr() == ("hwk", "mfa", "user")


async def test_with_a_max_age_only_the_methods_proven_within_it_are_stated() -> None:
    # The second factor was proven at an earlier sign-in and carried over:
    # it is no part of the sign-in the client accepts.
    request = await _stamped(
        _signed_in({"otp": _NOW - 2 * _AN_HOUR, "pwd": _NOW - 10}),
        max_age=_AN_HOUR,
    )

    assert request.get_amr() == ("pwd",)


async def test_without_a_max_age_every_method_proven_is_stated() -> None:
    request = await _stamped(_signed_in({"otp": _NOW - 2 * _AN_HOUR, "pwd": _NOW - 10}))

    assert request.get_amr() == ("mfa", "otp", "pwd")


async def test_a_method_proven_max_age_ago_is_still_within_it() -> None:
    request = await _stamped(_signed_in({"pwd": _NOW - _AN_HOUR}), max_age=_AN_HOUR)

    assert request.get_amr() == ("pwd",)


async def test_the_sign_in_time_is_the_newest_proof_whatever_the_max_age() -> None:
    request = await _stamped(
        _signed_in({"otp": _NOW - 2 * _AN_HOUR, "pwd": _NOW - 10}),
        max_age=_AN_HOUR,
    )

    assert request.get_auth_time() == _NOW - 10


async def test_a_demanded_sign_in_states_only_the_methods_proven_since_the_demand() -> None:
    # The one-time password was proven at an earlier sign-in and carried over:
    # it is no part of the fresh one the client demanded.
    request = await _stamped(
        _signed_in({"otp": _NOW - _AN_HOUR, "pwd": _NOW}),
        demanded_at=_NOW - 10,
    )

    assert request.get_amr() == ("pwd",)
    assert request.get_auth_time() == _NOW


async def test_a_demanded_sign_in_proving_two_factors_since_states_both() -> None:
    request = await _stamped(
        _signed_in({"otp": _NOW, "pwd": _NOW - 5}),
        demanded_at=_NOW - 10,
    )

    assert request.get_amr() == ("mfa", "otp", "pwd")


async def test_a_method_proven_the_second_the_demand_was_made_is_not_stated() -> None:
    # Proofs are whole seconds: one made the second the demand was made may
    # as well have come before it, so it counts for no sign-in made since.
    request = await _stamped(_signed_in({"pwd": _NOW}), demanded_at=_NOW)

    assert request.get_amr() == ()
    assert request.get_auth_time() is None


async def test_a_method_proven_a_second_after_the_demand_is_stated() -> None:
    request = await _stamped(_signed_in({"pwd": _NOW}), demanded_at=_NOW - 1)

    assert request.get_amr() == ("pwd",)
    assert request.get_auth_time() == _NOW


async def test_a_demanded_sign_in_never_made_states_neither_when_nor_how() -> None:
    request = await _stamped(_signed_in({"pwd": _NOW - _AN_HOUR}), demanded_at=_NOW - 10)

    assert request.get_auth_time() is None
    assert request.get_amr() == ()


async def test_a_max_age_still_bounds_a_demanded_sign_in() -> None:
    request = await _stamped(
        _signed_in({"otp": _NOW - 120, "pwd": _NOW}),
        max_age=60,
        demanded_at=_NOW - _AN_HOUR,
    )

    assert request.get_amr() == ("pwd",)


async def test_a_request_that_is_not_a_sign_in_is_left_alone() -> None:
    request = AuthorizationRequest()
    request.set_state("xyz")
    event = _event(request)

    await stamp_auth_time(
        event,
        _security(_signed_in({"pwd": _PASSWORD_PROOF})),
        SecondStepTrustResolver(),
        make_clock(),
        _demand(None),
    )

    assert event.get_authorization_request() is request
    assert request.get_state() == "xyz"


async def test_it_leaves_the_consent_decision_to_the_listeners_after_it() -> None:
    event = _event(OpenIdAuthorizationRequest())

    await stamp_auth_time(
        event,
        _security(_signed_in({"pwd": _PASSWORD_PROOF})),
        SecondStepTrustResolver(),
        make_clock(),
        _demand(None),
    )

    assert event.get_response() is None
    assert event.get_authorization_resolution() is AuthorizationRequestResolveEvent.DENIED
    assert event.is_propagation_stopped() is False


def test_it_runs_ahead_of_a_consent_listener_at_the_default_priority() -> None:
    assert AUTH_TIME_LISTENER_PRIORITY == 2048


def test_its_priority_is_public_from_the_package() -> None:
    assert xtr_security_openid_connect_server.AUTH_TIME_LISTENER_PRIORITY == 2048


class _NoDecision:
    """An authorization checker nothing asks."""

    async def is_granted(
        self,
        attribute: object,
        subject: object = None,
        access_decision: object = None,
    ) -> bool:
        del attribute, subject, access_decision

        raise AssertionError("nothing is checked here")  # pragma: no cover

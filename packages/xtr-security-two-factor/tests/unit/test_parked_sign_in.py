"""The pending sign-in a firewall's second step let through, parked on the request."""

from __future__ import annotations

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor._parked_sign_in import ParkedSignIn, park_sign_in, parked_sign_in
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.decorator.two_factor_form_context import TwoFactorFormContext


def _parked() -> ParkedSignIn:
    return ParkedSignIn(
        TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000),
        TwoFactorFormContext(
            firewall_name="main",
            provider_name="totp",
            other_provider_names=(),
            auth_code_parameter_name="_auth_code",
            trusted_parameter_name="_trusted",
            csrf_parameter_name="_csrf_token",
            csrf_token_id=None,
            check_path="/2fa_check",
            logout_path=None,
        ),
        realm="staff",
        auth_form_path="/2fa",
    )


def test_a_parked_sign_in_is_read_back_from_the_requests_state() -> None:
    bag: dict[str, object] = {}
    parked = _parked()

    park_sign_in(bag, parked)

    assert parked_sign_in(bag) is parked


def test_a_parked_sign_in_carries_its_firewalls_realm_and_form_path() -> None:
    parked = _parked()

    assert (parked.realm, parked.auth_form_path) == ("staff", "/2fa")


def test_a_request_nothing_was_parked_on_reads_no_sign_in() -> None:
    assert parked_sign_in({}) is None

"""The code a second step's submission carries, for the pending sign-in it proves."""

from __future__ import annotations

import pytest
from xtr_security_core.exception import InvalidArgumentError
from xtr_security_http.authenticator.passport.credentials.credentials_interface import (
    CredentialsInterface,
)

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator.passport.credentials.two_factor_code_credentials import (
    TwoFactorCodeCredentials,
)


def _pending() -> TwoFactorToken:
    """Return a pending step over a password's token."""
    return TwoFactorToken(a_first_factor_token(), "main", ["totp"], 1_700_000_000)


def test_it_is_a_credential_a_passport_carries() -> None:
    assert isinstance(TwoFactorCodeCredentials(_pending(), "123456"), CredentialsInterface)


def test_it_carries_the_pending_sign_in_the_code_was_submitted_for() -> None:
    pending = _pending()

    assert TwoFactorCodeCredentials(pending, "123456").get_two_factor_token() is pending


def test_it_carries_the_code_as_it_was_submitted() -> None:
    assert TwoFactorCodeCredentials(_pending(), " 123 456 ").get_code() == " 123 456 "


def test_it_waits_to_be_checked() -> None:
    assert not TwoFactorCodeCredentials(_pending(), "123456").is_resolved()


def test_a_code_proven_resolves_it() -> None:
    credentials = TwoFactorCodeCredentials(_pending(), "123456")

    credentials.mark_resolved()

    assert credentials.is_resolved()


def test_a_code_proven_can_no_longer_be_read() -> None:
    credentials = TwoFactorCodeCredentials(_pending(), "123456")
    credentials.mark_resolved()

    with pytest.raises(InvalidArgumentError, match="erased"):
        _ = credentials.get_code()


def test_a_code_the_provider_proved_is_not_one_in_its_place() -> None:
    credentials = TwoFactorCodeCredentials(_pending(), "123456")
    credentials.mark_resolved()

    assert not credentials.is_resolved_in_place_of_the_provider()


def test_a_code_of_its_own_kind_proves_the_step_in_place_of_the_provider() -> None:
    credentials = TwoFactorCodeCredentials(_pending(), "ABCD-EFGH-IJKL-MNOP")
    credentials.mark_resolved(in_place_of_the_provider=True)

    assert credentials.is_resolved()
    assert credentials.is_resolved_in_place_of_the_provider()

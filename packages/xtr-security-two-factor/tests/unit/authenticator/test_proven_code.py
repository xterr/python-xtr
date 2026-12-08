"""What a code proved, kept from the token's creation to the login's success."""

from __future__ import annotations

import pytest

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.authenticator._proven_code import (
    ProvenCode,
    complete_current_provider,
)
from xtr_security_two_factor.exception import TwoFactorProviderLogicError


def _pending(*, prepared: bool) -> TwoFactorToken:
    pending = TwoFactorToken(a_first_factor_token(), "main", ["totp", "email"], 1_700_000_000)
    if prepared:
        pending.set_two_factor_provider_prepared("totp")
    return pending


def test_the_provider_a_code_proved_is_taken_off_the_pending_token() -> None:
    pending = _pending(prepared=True)

    complete_current_provider(pending, in_place_of_the_provider=False)

    assert pending.get_two_factor_providers() == ("email",)


def test_a_code_in_place_of_an_unprepared_provider_completes_it() -> None:
    pending = _pending(prepared=False)

    complete_current_provider(pending, in_place_of_the_provider=True)

    assert pending.get_two_factor_providers() == ("email",)


def test_a_providers_own_code_for_an_unprepared_provider_is_a_logic_error() -> None:
    with pytest.raises(TwoFactorProviderLogicError):
        complete_current_provider(_pending(prepared=False), in_place_of_the_provider=False)


def test_a_pending_token_owing_nothing_is_left_as_it_is() -> None:
    pending = _pending(prepared=True)
    complete_current_provider(pending, in_place_of_the_provider=False)
    pending.set_two_factor_provider_prepared("email")
    complete_current_provider(pending, in_place_of_the_provider=False)

    complete_current_provider(pending, in_place_of_the_provider=False)

    assert pending.all_two_factor_providers_authenticated()


def test_what_a_code_proved_is_kept_as_it_was_handed() -> None:
    pending = _pending(prepared=True)
    token = pending.get_authenticated_token()

    proven = ProvenCode(token, pending, in_place_of_the_provider=True)

    assert (proven.token, proven.pending, proven.in_place_of_the_provider) == (
        token,
        pending,
        True,
    )

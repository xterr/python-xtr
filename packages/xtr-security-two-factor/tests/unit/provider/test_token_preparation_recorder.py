"""Recording preparations on the pending token the storage holds."""

from __future__ import annotations

from typing import TYPE_CHECKING

import pytest
from xtr_security_core.authentication.token.storage.token_storage import TokenStorage

from tests.support.sign_in import a_first_factor_token
from xtr_security_two_factor.authentication.token.two_factor_token import TwoFactorToken
from xtr_security_two_factor.exception.unexpected_token_error import UnexpectedTokenError
from xtr_security_two_factor.provider.token_preparation_recorder import TokenPreparationRecorder

if TYPE_CHECKING:
    from xtr_security_core.authentication.token.token_interface import TokenInterface


def _pending(firewall_name: str = "main") -> TwoFactorToken:
    return TwoFactorToken(a_first_factor_token(), firewall_name, ["totp", "email"], 1_700_000_000)


def _recorder(token: TokenInterface | None) -> TokenPreparationRecorder:
    storage = TokenStorage()
    storage.set_token(token)
    return TokenPreparationRecorder(storage)


def test_it_records_a_preparation_on_the_pending_token_the_storage_holds() -> None:
    pending = _pending()

    _recorder(pending).set_two_factor_provider_prepared("main", "email")

    assert pending.is_two_factor_provider_prepared("email")


def test_it_reads_a_preparation_off_the_pending_token() -> None:
    pending = _pending()
    pending.set_two_factor_provider_prepared("email")

    assert _recorder(pending).is_two_factor_provider_prepared("main", "email")


def test_a_provider_never_prepared_reads_as_not_prepared() -> None:
    assert not _recorder(_pending()).is_two_factor_provider_prepared("main", "email")


def test_recording_with_no_token_stored_is_refused() -> None:
    with pytest.raises(UnexpectedTokenError, match="no pending two-factor token"):
        _recorder(None).set_two_factor_provider_prepared("main", "email")


def test_reading_a_signed_in_token_is_refused() -> None:
    with pytest.raises(UnexpectedTokenError, match="no pending two-factor token"):
        _ = _recorder(a_first_factor_token()).is_two_factor_provider_prepared("main", "email")


def test_a_pending_token_of_another_firewall_is_refused_naming_both() -> None:
    with pytest.raises(UnexpectedTokenError, match=r'"admin".*"main"'):
        _recorder(_pending("admin")).set_two_factor_provider_prepared("main", "email")

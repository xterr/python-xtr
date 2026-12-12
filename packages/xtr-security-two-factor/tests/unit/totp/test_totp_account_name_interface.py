"""A user who names the account an authenticator app shows them under."""

from __future__ import annotations

from typing import final

from tests.support.sign_in import a_user
from xtr_security_two_factor.totp.totp_account_name_interface import TotpAccountNameInterface


@final
class _NamingUser:
    def get_totp_account_name(self) -> str:
        return "ada@example.com"


def test_a_user_naming_the_account_answers_to_it() -> None:
    assert isinstance(_NamingUser(), TotpAccountNameInterface)


def test_a_user_naming_none_does_not() -> None:
    assert not isinstance(a_user(), TotpAccountNameInterface)

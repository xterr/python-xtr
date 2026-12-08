"""The stored emailed code a deployment gets when it asks for no columns of its own."""

from __future__ import annotations

from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode


def test_it_is_the_abstract_code() -> None:
    assert issubclass(EmailAuthCode, AbstractEmailAuthCode)


def test_it_adds_nothing_to_it() -> None:
    added = {name for name in vars(EmailAuthCode) if not name.startswith("_")}

    assert added == set()

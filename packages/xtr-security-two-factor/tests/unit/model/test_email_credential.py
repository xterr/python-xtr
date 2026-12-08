"""The stored email address a deployment gets when it asks for nothing more."""

from __future__ import annotations

from xtr_security_two_factor.model.abstract_email_credential import AbstractEmailCredential
from xtr_security_two_factor.model.email_credential import EmailCredential


def test_it_is_the_abstract_address() -> None:
    assert issubclass(EmailCredential, AbstractEmailCredential)


def test_it_adds_nothing_to_it() -> None:
    added = {name for name in vars(EmailCredential) if not name.startswith("_")}

    assert added == set()

"""The stored authenticator-app enrolment a deployment gets when it asks for nothing more."""

from __future__ import annotations

from xtr_security_two_factor.model.abstract_totp_credential import AbstractTotpCredential
from xtr_security_two_factor.model.totp_credential import TotpCredential


def test_it_is_the_abstract_enrolment() -> None:
    assert issubclass(TotpCredential, AbstractTotpCredential)


def test_it_adds_nothing_to_it() -> None:
    added = {name for name in vars(TotpCredential) if not name.startswith("_")}

    assert added == set()

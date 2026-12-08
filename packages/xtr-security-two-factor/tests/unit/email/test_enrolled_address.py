"""Reading the address a user enrols for codes by email, as the mailer will write it."""

from __future__ import annotations

import sys

import pytest

from xtr_security_two_factor.email._enrolled_address import enrolled_address
from xtr_security_two_factor.exception import InvalidConfigurationError, InvalidRecipientError


def test_the_domain_is_written_in_lower_case_and_the_mailbox_as_typed() -> None:
    assert enrolled_address("  Ada.Lovelace@Example.COM ") == "Ada.Lovelace@example.com"


@pytest.mark.parametrize("typed", ["", "ada", "ada@", "@example.com", "a b@example.com"])
def test_what_is_no_email_address_is_refused(typed: str) -> None:
    with pytest.raises(InvalidRecipientError):
        _ = enrolled_address(typed)


@pytest.mark.parametrize(
    "typed",
    ['"ada smith"@example.com', '"ada"@example.com', "ada@[192.0.2.1]", "ada@[IPv6:2001:db8::1]"],
)
def test_a_quoted_mailbox_or_an_address_literal_is_refused(typed: str) -> None:
    with pytest.raises(
        InvalidRecipientError, match="quotes its mailbox or names an address literal"
    ):
        _ = enrolled_address(typed)


def test_without_the_mailer_extra_the_extra_is_named(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setitem(sys.modules, "xtr_mime", None)

    with pytest.raises(InvalidConfigurationError, match=r"xtr-security-two-factor\[mailer\]"):
        _ = enrolled_address("ada@example.com")

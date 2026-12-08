"""What a log may say of an email of the step that could not be sent."""

from __future__ import annotations

from xtr_security_two_factor.email._failure_report import failure_report
from xtr_security_two_factor.exception import AuthCodeNotSentError


def test_the_transports_own_error_is_named_by_its_type_alone() -> None:
    error = AuthCodeNotSentError("The transport refused it.")
    error.__cause__ = ConnectionRefusedError("550 ada@example.com: no such mailbox")

    report = failure_report(error, "ada@example.com")

    assert report == {"error": "ConnectionRefusedError", "recipient": "a***@e***.com"}


def test_an_error_with_no_cause_is_named_by_its_own_type() -> None:
    report = failure_report(AuthCodeNotSentError("Not sent."), "ada@example.com")

    assert report == {"error": "AuthCodeNotSentError", "recipient": "a***@e***.com"}


def test_nothing_of_the_address_but_its_mask_is_said() -> None:
    report = failure_report(RuntimeError("ada@example.com"), "ada@example.com")

    assert "ada@example.com" not in str(report)

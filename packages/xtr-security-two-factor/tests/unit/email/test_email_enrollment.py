"""Enrolling an email address codes are sent to, and confirming it with a code sent there."""

from __future__ import annotations

import pytest
from xtr_security_http.event import FactorChangedEvent

from tests.support.announcements import Announcements
from tests.support.emails import Sending, sending
from tests.support.models import EARLIER, an_email_credential
from tests.support.sign_in import a_user
from xtr_security_two_factor.email.email_enrollment import EmailEnrollment
from xtr_security_two_factor.email.email_resend_result import EmailResendResult
from xtr_security_two_factor.exception import InvalidRecipientError
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

pytestmark = pytest.mark.anyio


def _enrollment(
    sent: Sending,
    credentials: EmailCredentialRepository,
    *,
    max_attempts: int = 5,
    announcements: Announcements | None = None,
) -> EmailEnrollment:
    return EmailEnrollment(
        credentials,
        sent.codes,
        sent.hasher,
        sent.generator(),
        (announcements or Announcements()).dispatcher,
        max_attempts=max_attempts,
        clock=sent.clock,
    )


def _code_to(sent: Sending, recipient: str) -> str:
    return next(mail.code for mail in reversed(sent.mailer.sent) if mail.recipient == recipient)


async def test_beginning_keeps_the_address_begun_and_sends_it_an_enrolment_code() -> None:
    sent, credentials = sending(), EmailCredentialRepository()

    result = await _enrollment(sent, credentials).begin(a_user(), "ada@Example.com")

    begun = await credentials.find_pending("default", "ada")
    assert result == EmailResendResult(sent=True)
    assert begun is not None
    assert begun.get_recipient() == "ada@example.com"
    assert [(mail.recipient, mail.purpose) for mail in sent.mailer.sent] == [
        ("ada@example.com", "enrollment"),
    ]


async def test_an_address_that_is_none_is_refused_and_nothing_kept() -> None:
    sent, credentials = sending(), EmailCredentialRepository()

    with pytest.raises(InvalidRecipientError):
        _ = await _enrollment(sent, credentials).begin(a_user(), "not an address")

    assert await credentials.find_pending("default", "ada") is None


async def test_the_right_code_confirms_the_address_and_it_replaces_the_one_before() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    await credentials.save(
        an_email_credential("old", recipient="old@example.com", confirmed_at=EARLIER),
    )
    enrollment = _enrollment(sent, credentials)
    _ = await enrollment.begin(a_user(), "new@example.com")

    confirmed = await enrollment.confirm(a_user(), _code_to(sent, "new@example.com"))

    address = await credentials.find("default", "ada")
    assert confirmed is True
    assert address is not None
    assert address.get_recipient() == "new@example.com"


async def test_until_confirmed_the_address_before_is_the_one_codes_go_to() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    await credentials.save(
        an_email_credential("old", recipient="old@example.com", confirmed_at=EARLIER),
    )

    _ = await _enrollment(sent, credentials).begin(a_user(), "new@example.com")

    address = await credentials.find("default", "ada")
    assert address is not None
    assert address.get_recipient() == "old@example.com"


async def test_a_wrong_code_confirms_nothing_and_is_counted() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    enrollment = _enrollment(sent, credentials, max_attempts=1)
    _ = await enrollment.begin(a_user(), "ada@example.com")
    code = _code_to(sent, "ada@example.com")

    wrong = await enrollment.confirm(a_user(), f"{code[:-1]}{(int(code[-1]) + 1) % 10}")
    right_too_late = await enrollment.confirm(a_user(), code)

    assert (wrong, right_too_late) == (False, False)


async def test_a_code_sent_to_one_address_never_confirms_another_begun_since() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    enrollment = _enrollment(sent, credentials)
    _ = await enrollment.begin(a_user(), "first@example.com")
    first = _code_to(sent, "first@example.com")
    sent.clock.sleep(61)
    _ = await enrollment.begin(a_user(), "second@example.com")

    assert await enrollment.confirm(a_user(), first) is False
    assert await enrollment.confirm(a_user(), _code_to(sent, "second@example.com")) is True


async def test_beginning_again_too_soon_leaves_the_code_before_confirming_nothing() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    enrollment = _enrollment(sent, credentials)
    _ = await enrollment.begin(a_user(), "first@example.com")
    first = _code_to(sent, "first@example.com")

    held_back = await enrollment.begin(a_user(), "second@example.com")

    assert held_back == EmailResendResult(sent=False, retry_after=60)
    assert await enrollment.confirm(a_user(), first) is False
    assert await credentials.find("default", "ada") is None


async def test_beginning_again_once_the_wait_is_over_spends_the_code_sent_before() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    enrollment = _enrollment(sent, credentials)
    _ = await enrollment.begin(a_user(), "first@example.com")
    before = await sent.codes.find_last("default", "ada", "enrollment")
    sent.clock.sleep(60)

    _ = await enrollment.begin(a_user(), "second@example.com")

    assert before is not None
    assert before.is_used() is True


async def test_with_nothing_begun_nothing_is_confirmed() -> None:
    sent, credentials = sending(), EmailCredentialRepository()

    assert await _enrollment(sent, credentials).confirm(a_user(), "123456") is False


async def test_the_address_begun_is_sent_a_fresh_code_once_the_wait_is_over() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    enrollment = _enrollment(sent, credentials)
    _ = await enrollment.begin(a_user(), "ada@example.com")

    too_soon = await enrollment.resend(a_user())
    sent.clock.sleep(60)
    again = await enrollment.resend(a_user())

    assert too_soon == EmailResendResult(sent=False, retry_after=60)
    assert again == EmailResendResult(sent=True)


async def test_with_nothing_begun_nothing_is_sent_again() -> None:
    sent = sending()

    assert await _enrollment(sent, EmailCredentialRepository()).resend(a_user()) == (
        EmailResendResult(sent=False)
    )


async def test_a_code_the_mailer_could_not_send_is_told_and_the_address_kept_begun() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    sent.mailer.refusing = True

    result = await _enrollment(sent, credentials).begin(a_user(), "ada@example.com")

    assert result == EmailResendResult(sent=False, send_failed=True)
    assert await credentials.find_pending("default", "ada") is not None


async def test_removing_forgets_the_addresses_and_every_code_sent_to_them() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    await credentials.save(an_email_credential(confirmed_at=EARLIER))
    enrollment = _enrollment(sent, credentials)
    _ = await enrollment.begin(a_user(), "new@example.com")

    removed = await enrollment.remove(a_user())

    assert removed is True
    assert await credentials.find("default", "ada") is None
    assert await credentials.find_pending("default", "ada") is None
    assert await sent.codes.find_last("default", "ada", "enrollment") is None


async def test_removing_with_no_address_says_so() -> None:
    assert await _enrollment(sending(), EmailCredentialRepository()).remove(a_user()) is False


async def test_confirming_announces_the_address_enrolled_told_to_the_one_replaced() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    await credentials.save(
        an_email_credential("old", recipient="old@example.com", confirmed_at=EARLIER),
    )
    announcements = Announcements(FactorChangedEvent)
    enrollment = _enrollment(sent, credentials, announcements=announcements)
    _ = await enrollment.begin(a_user(), "new@example.com")

    _ = await enrollment.confirm(a_user(), _code_to(sent, "new@example.com"))

    assert announcements.factor_changes() == [
        ("ada", "default", "email", "enrolled", "old@example.com"),
    ]


async def test_confirming_a_first_address_names_none_replaced() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    announcements = Announcements(FactorChangedEvent)
    enrollment = _enrollment(sent, credentials, announcements=announcements)
    _ = await enrollment.begin(a_user(), "ada@example.com", realm="staff")

    _ = await enrollment.confirm(a_user(), _code_to(sent, "ada@example.com"), realm="staff")

    assert announcements.factor_changes() == [("ada", "staff", "email", "enrolled", None)]


async def test_a_code_confirming_nothing_announces_nothing() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    announcements = Announcements(FactorChangedEvent)
    enrollment = _enrollment(sent, credentials, announcements=announcements)
    _ = await enrollment.begin(a_user(), "ada@example.com")

    _ = await enrollment.confirm(a_user(), "000000")

    assert announcements.events == []


async def test_removing_announces_the_address_removed_told_to_it() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    await credentials.save(an_email_credential(confirmed_at=EARLIER))
    announcements = Announcements(FactorChangedEvent)

    _ = await _enrollment(sent, credentials, announcements=announcements).remove(a_user())

    assert announcements.factor_changes() == [
        ("ada", "default", "email", "removed", "ada@example.com"),
    ]


async def test_removing_an_address_only_begun_names_none_to_tell() -> None:
    sent, credentials = sending(), EmailCredentialRepository()
    announcements = Announcements(FactorChangedEvent)
    enrollment = _enrollment(sent, credentials, announcements=announcements)
    _ = await enrollment.begin(a_user(), "new@example.com")

    _ = await enrollment.remove(a_user())

    assert announcements.factor_changes() == [("ada", "default", "email", "removed", None)]


async def test_removing_with_no_address_announces_nothing() -> None:
    announcements = Announcements(FactorChangedEvent)

    _ = await _enrollment(
        sending(),
        EmailCredentialRepository(),
        announcements=announcements,
    ).remove(a_user())

    assert announcements.events == []


def test_its_reading_names_the_tries_a_code_takes() -> None:
    enrollment = _enrollment(sending(), EmailCredentialRepository(), max_attempts=3)

    assert repr(enrollment) == "EmailEnrollment(max_attempts=3)"

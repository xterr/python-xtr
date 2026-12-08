"""Sending a pending sign-in's emailed code again, on the user's asking."""

from __future__ import annotations

import pytest

from tests.support.emails import Sending, sending
from tests.support.models import EARLIER, NOW, an_email_credential
from tests.support.sign_in import a_user
from xtr_security_two_factor.email.email_code_resender import EmailCodeResender
from xtr_security_two_factor.email.email_resend_result import EmailResendResult
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

pytestmark = pytest.mark.anyio


async def _confirmed(recipient: str = "ada@example.com") -> EmailCredentialRepository:
    """Return a repository holding ada's confirmed address."""
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential(recipient=recipient, confirmed_at=EARLIER))
    return credentials


def _resender(
    sent: Sending,
    credentials: EmailCredentialRepository,
    *,
    resend_interval: int = 60,
) -> EmailCodeResender:
    return EmailCodeResender(credentials, sent.generator(resend_interval=resend_interval))


async def test_a_fresh_code_goes_to_the_confirmed_address() -> None:
    sent = sending()

    result = await _resender(sent, await _confirmed()).resend(a_user(), "default")

    assert result == EmailResendResult(sent=True)
    assert [(mail.recipient, mail.purpose) for mail in sent.mailer.sent] == [
        ("ada@example.com", "sign_in"),
    ]


async def test_a_code_sent_again_spends_the_one_sent_before() -> None:
    sent = sending()
    resender = _resender(sent, await _confirmed())
    _ = await resender.resend(a_user(), "default")
    first = await sent.codes.find_active("default", "ada", "sign_in", NOW)
    sent.clock.sleep(60)

    _ = await resender.resend(a_user(), "default")

    assert first is not None
    assert first.is_used() is True


async def test_asked_again_too_soon_nothing_is_sent_and_the_wait_is_told() -> None:
    sent = sending()
    resender = _resender(sent, await _confirmed())
    _ = await resender.resend(a_user(), "default")
    sent.clock.sleep(15)

    result = await resender.resend(a_user(), "default")

    assert result == EmailResendResult(sent=False, retry_after=45)
    assert len(sent.mailer.sent) == 1


async def test_a_code_the_mailer_could_not_send_is_told_and_the_live_one_kept() -> None:
    sent = sending()
    resender = _resender(sent, await _confirmed(), resend_interval=0)
    _ = await resender.resend(a_user(), "default")
    live = await sent.codes.find_active("default", "ada", "sign_in", NOW)
    sent.mailer.refusing = True

    result = await resender.resend(a_user(), "default")

    assert result == EmailResendResult(sent=False, send_failed=True)
    assert live is not None
    assert live.is_used() is False


async def test_a_user_with_no_confirmed_address_is_sent_nothing() -> None:
    sent = sending()
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential())

    result = await _resender(sent, credentials).resend(a_user(), "default")

    assert result == EmailResendResult(sent=False)
    assert sent.mailer.sent == []


async def test_a_code_may_be_sent_now_when_none_was() -> None:
    sent = sending()

    assert await _resender(sent, await _confirmed()).available_in(a_user(), "default") == 0


async def test_the_wait_left_since_the_last_code_is_told() -> None:
    sent = sending()
    resender = _resender(sent, await _confirmed())
    _ = await resender.resend(a_user(), "default")
    sent.clock.sleep(20)

    assert await resender.available_in(a_user(), "default") == 40


async def test_once_the_interval_passed_no_wait_is_told() -> None:
    sent = sending()
    resender = _resender(sent, await _confirmed())
    _ = await resender.resend(a_user(), "default")
    sent.clock.sleep(90)

    assert await resender.available_in(a_user(), "default") == 0


async def test_the_wait_told_is_the_senders_a_limit_reached_included() -> None:
    sent = sending(send_limit=1)
    resender = _resender(sent, await _confirmed())
    _ = await resender.resend(a_user(), "default")
    sent.clock.sleep(90)

    assert await resender.available_in(a_user(), "default") == 3600 - 90


async def test_no_wait_is_told_without_a_confirmed_address() -> None:
    assert (
        await _resender(sending(), EmailCredentialRepository()).available_in(
            a_user(),
            "default",
        )
        == 0
    )


async def test_the_confirmed_address_is_told_masked() -> None:
    resender = _resender(sending(), await _confirmed("jane@example.com"))

    assert await resender.masked_recipient(a_user(), "default") == "j***@e***.com"


async def test_no_address_is_told_without_a_confirmed_one() -> None:
    resender = _resender(sending(), EmailCredentialRepository())

    assert await resender.masked_recipient(a_user(), "default") is None


def test_its_reading_names_only_the_type() -> None:
    assert repr(_resender(sending(), EmailCredentialRepository())) == "EmailCodeResender()"

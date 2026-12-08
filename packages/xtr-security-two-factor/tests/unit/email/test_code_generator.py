"""Making a code, keeping it as a keyed hash, and emailing it."""

from __future__ import annotations

import asyncio
from datetime import timedelta
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_logging_contracts import EXCEPTION_KEY, Level

from tests.support.emails import SECRET, sending
from tests.support.models import NOW, an_email_credential
from tests.support.recording_logger import RecordingLogger
from tests.support.sign_in import a_user
from xtr_security_two_factor.event.email_code_sent_event import EmailCodeSentEvent
from xtr_security_two_factor.exception import AuthCodeNotSentError
from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.email_auth_code_repository import (
    EmailAuthCodeRepository,
)

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.email_auth_code_interface import EmailAuthCodeInterface

pytestmark = pytest.mark.anyio


@final
class _UnkeepableCodes(EmailAuthCodeRepositoryInterface):
    """A store of codes that is down when a code is kept, and reads as an empty one otherwise."""

    def __init__(self) -> None:
        self._read = EmailAuthCodeRepository()

    @override
    async def find_active(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
        now: datetime,
    ) -> EmailAuthCodeInterface | None:
        return await self._read.find_active(realm, user_identifier, purpose, now)

    @override
    async def find_last(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
    ) -> EmailAuthCodeInterface | None:
        return await self._read.find_last(realm, user_identifier, purpose)

    @override
    async def issue(self, code: EmailAuthCodeInterface) -> None:
        raise ConnectionError("ada@example.com: the store is down")

    @override
    async def spend(self, code: EmailAuthCodeInterface, used_at: datetime) -> bool:
        return await self._read.spend(code, used_at)

    @override
    async def record_failure(
        self,
        code: EmailAuthCodeInterface,
        max_attempts: int,
        failed_at: datetime,
    ) -> int:
        return await self._read.record_failure(code, max_attempts, failed_at)

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        await self._read.remove_all(realm, user_identifier)

    @override
    async def clear_expired(self, now: datetime) -> int:
        return await self._read.clear_expired(now)


async def test_a_code_is_emailed_to_the_address_of_the_credential() -> None:
    sent = sending()

    waited = await sent.generator().generate_and_send(
        a_user(),
        an_email_credential(recipient="ada@example.com", confirmed_at=NOW),
        "sign_in",
    )

    assert waited == 0
    assert [(mail.recipient, mail.purpose, mail.lifetime) for mail in sent.mailer.sent] == [
        ("ada@example.com", "sign_in", 600),
    ]


@pytest.mark.parametrize("digits", [6, 7, 8])
async def test_a_code_is_as_many_digits_as_configured(digits: int) -> None:
    sent = sending()

    _ = await sent.generator(digits=digits).generate_and_send(
        a_user(),
        an_email_credential(confirmed_at=NOW),
        "sign_in",
    )

    code = sent.mailer.sent[0].code
    assert len(code) == digits
    assert code.isdigit()


async def test_the_code_is_kept_as_its_keyed_hash_bound_to_the_address() -> None:
    sent = sending()

    _ = await sent.generator().generate_and_send(
        a_user(),
        an_email_credential("email-7", confirmed_at=NOW),
        "sign_in",
    )
    kept = await sent.codes.find_active("default", "ada", "sign_in", NOW)

    assert kept is not None
    code = sent.mailer.sent[0].code
    assert code not in kept.get_code_hash()
    assert kept.get_credential_identifier() == "email-7"
    assert (kept.get_sent_at(), kept.get_expires_at()) == (NOW, NOW + timedelta(minutes=10))
    assert sent.hasher.verify(
        kept.get_code_hash(),
        code,
        purpose="sign_in",
        realm="default",
        user_identifier="ada",
        identifier=kept.get_identifier(),
    )


async def test_the_code_sent_is_announced_without_the_code() -> None:
    sent = sending()

    _ = await sent.generator().generate_and_send(
        a_user(),
        an_email_credential(recipient="ada@example.com", confirmed_at=NOW),
        "enrollment",
    )

    announced = sent.announcements.events
    assert len(announced) == 1
    event = announced[0]
    assert isinstance(event, EmailCodeSentEvent)
    assert (event.get_realm(), event.get_purpose(), event.get_recipient()) == (
        "default",
        "enrollment",
        "ada@example.com",
    )
    assert event.get_expires_at() == NOW + timedelta(minutes=10)
    assert event.get_user().get_user_identifier() == "ada"
    assert sent.mailer.sent[0].code not in repr(event)


async def test_a_code_asked_for_too_soon_is_not_sent_and_the_wait_is_told() -> None:
    sent = sending()
    generator = sent.generator(resend_interval=60)
    credential = an_email_credential(confirmed_at=NOW)
    _ = await generator.generate_and_send(a_user(), credential, "sign_in")
    first = await sent.codes.find_active("default", "ada", "sign_in", NOW)
    sent.clock.sleep(20)

    waited = await generator.generate_and_send(a_user(), credential, "sign_in")

    assert waited == 40
    assert len(sent.mailer.sent) == 1
    assert await sent.codes.find_active("default", "ada", "sign_in", sent.clock.now()) is first


async def test_once_the_interval_passed_a_new_code_replaces_the_one_sent_before() -> None:
    sent = sending()
    generator = sent.generator(resend_interval=60)
    credential = an_email_credential(confirmed_at=NOW)
    _ = await generator.generate_and_send(a_user(), credential, "sign_in")
    first = await sent.codes.find_active("default", "ada", "sign_in", NOW)
    assert first is not None
    sent.clock.sleep(60)

    waited = await generator.generate_and_send(a_user(), credential, "sign_in")
    live = await sent.codes.find_active("default", "ada", "sign_in", sent.clock.now())

    assert waited == 0
    assert len(sent.mailer.sent) == 2
    assert first.is_used() is True
    assert live is not None
    assert live is not first


async def test_the_interval_is_kept_per_purpose() -> None:
    sent = sending()
    generator = sent.generator()
    credential = an_email_credential(confirmed_at=NOW)
    _ = await generator.generate_and_send(a_user(), credential, "sign_in")

    waited = await generator.generate_and_send(a_user(), credential, "enrollment")

    assert waited == 0
    assert len(sent.mailer.sent) == 2


async def test_a_code_past_the_send_limit_is_not_sent_and_the_live_code_is_kept() -> None:
    sent = sending(send_limit=1)
    generator = sent.generator(resend_interval=0)
    credential = an_email_credential(confirmed_at=NOW)
    _ = await generator.generate_and_send(a_user(), credential, "sign_in")
    live = await sent.codes.find_active("default", "ada", "sign_in", NOW)

    waited = await generator.generate_and_send(a_user(), credential, "sign_in")

    assert waited > 0
    assert len(sent.mailer.sent) == 1
    assert live is not None
    assert live.is_used() is False


def test_its_reading_names_the_shape_of_the_codes() -> None:
    assert repr(sending().generator(digits=8)) == "CodeGenerator(digits=8, lifetime=600)"


async def test_a_code_the_mailer_could_not_send_is_not_kept_and_the_live_one_works() -> None:
    sent = sending()
    generator = sent.generator(resend_interval=0)
    credential = an_email_credential(confirmed_at=NOW)
    _ = await generator.generate_and_send(a_user(), credential, "sign_in")
    live = await sent.codes.find_active("default", "ada", "sign_in", NOW)
    sent.mailer.refusing = True

    with pytest.raises(AuthCodeNotSentError):
        _ = await generator.generate_and_send(a_user(), credential, "sign_in")

    assert live is not None
    assert live.is_used() is False
    assert await sent.codes.find_active("default", "ada", "sign_in", NOW) is live


async def test_a_code_the_mailer_could_not_send_is_announced_as_nothing() -> None:
    sent = sending()
    sent.mailer.refusing = True

    with pytest.raises(AuthCodeNotSentError):
        _ = await sent.generator().generate_and_send(
            a_user(),
            an_email_credential(confirmed_at=NOW),
            "sign_in",
        )

    assert sent.announcements.events == []
    assert await sent.codes.find_last("default", "ada", "sign_in") is None


async def test_a_code_the_mailer_could_not_send_is_logged_with_its_cause() -> None:
    sent = sending()
    sent.mailer.refusing = True
    logger = RecordingLogger()

    with pytest.raises(AuthCodeNotSentError):
        _ = await sent.generator(logger=logger).generate_and_send(
            a_user(),
            an_email_credential(recipient="ada@example.com", confirmed_at=NOW),
            "enrollment",
        )

    [record] = logger.records
    assert record.level == Level.ERROR
    assert record.context == {
        "realm": "default",
        "purpose": "enrollment",
        "error": "AuthCodeNotSentError",
        "recipient": "a***@e***.com",
    }
    assert EXCEPTION_KEY not in record.context


async def test_two_asking_at_once_send_one_email_and_keep_one_live_code() -> None:
    sent = sending()
    sent.mailer.yielding = True
    generator = sent.generator()
    credential = an_email_credential(confirmed_at=NOW)

    waits = await asyncio.gather(
        generator.generate_and_send(a_user(), credential, "sign_in"),
        generator.generate_and_send(a_user(), credential, "sign_in"),
    )

    assert sorted(waits) == [0, 60]
    assert len(sent.mailer.sent) == 1
    live = await sent.codes.find_active("default", "ada", "sign_in", NOW)
    assert live is not None
    assert live is await sent.codes.find_last("default", "ada", "sign_in")


async def test_a_code_the_mailer_could_not_send_holds_the_next_back_for_the_interval() -> None:
    sent = sending()
    generator = sent.generator(resend_interval=60)
    credential = an_email_credential(confirmed_at=NOW)
    sent.mailer.refusing = True
    with pytest.raises(AuthCodeNotSentError):
        _ = await generator.generate_and_send(a_user(), credential, "sign_in")
    sent.mailer.refusing = False
    sent.clock.sleep(10)

    waited = await generator.generate_and_send(a_user(), credential, "sign_in")

    assert waited == 50
    assert sent.mailer.sent == []


async def test_a_code_the_mailer_could_not_send_is_not_counted_against_the_limit() -> None:
    sent = sending(send_limit=1)
    generator = sent.generator(resend_interval=60)
    credential = an_email_credential(confirmed_at=NOW)
    sent.mailer.refusing = True
    with pytest.raises(AuthCodeNotSentError):
        _ = await generator.generate_and_send(a_user(), credential, "sign_in")
    sent.mailer.refusing = False
    sent.clock.sleep(60)

    waited = await generator.generate_and_send(a_user(), credential, "sign_in")

    assert waited == 0
    assert len(sent.mailer.sent) == 1


async def test_a_code_sent_that_could_not_be_kept_is_answered_as_not_sent() -> None:
    sent = sending()
    sent.codes = _UnkeepableCodes()

    with pytest.raises(AuthCodeNotSentError) as refused:
        _ = await sent.generator().generate_and_send(
            a_user(),
            an_email_credential(confirmed_at=NOW),
            "sign_in",
        )

    assert isinstance(refused.value.__cause__, ConnectionError)
    assert sent.announcements.events == []


async def test_a_code_sent_that_could_not_be_kept_is_logged_without_the_address() -> None:
    sent = sending()
    sent.codes = _UnkeepableCodes()
    logger = RecordingLogger()

    with pytest.raises(AuthCodeNotSentError):
        _ = await sent.generator(logger=logger).generate_and_send(
            a_user(),
            an_email_credential(recipient="ada@example.com", confirmed_at=NOW),
            "sign_in",
        )

    [record] = logger.records
    assert record.context == {
        "realm": "default",
        "purpose": "sign_in",
        "error": "ConnectionError",
        "recipient": "a***@e***.com",
    }
    assert "ada@example.com" not in record.message


async def test_the_wait_before_a_code_is_told_without_sending_one() -> None:
    sent = sending()
    generator = sent.generator(resend_interval=60)
    credential = an_email_credential(confirmed_at=NOW)
    _ = await generator.generate_and_send(a_user(), credential, "sign_in")
    sent.clock.sleep(25)

    assert await generator.available_in(credential, "sign_in") == 35
    assert await generator.available_in(credential, "enrollment") == 0
    assert len(sent.mailer.sent) == 1


def test_the_secret_of_these_tests_is_long_enough() -> None:
    assert len(SECRET.encode()) >= 32

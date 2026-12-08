"""Telling a user's confirmed address that their second factors changed."""

from __future__ import annotations

import pytest
from xtr_logging_contracts import Level

from tests.support.emails import FactorChangeNotice, RecordingAuthCodeMailer
from tests.support.models import EARLIER, an_email_credential
from tests.support.recording_logger import RecordingLogger
from tests.support.sign_in import a_user
from xtr_security_two_factor.event.two_factor_enrolled_event import TwoFactorEnrolledEvent
from xtr_security_two_factor.event.two_factor_removed_event import TwoFactorRemovedEvent
from xtr_security_two_factor.event_listener.factor_change_notice_listener import (
    FactorChangeNoticeListener,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

pytestmark = pytest.mark.anyio


async def _listener(
    mailer: RecordingAuthCodeMailer,
    logger: RecordingLogger | None = None,
    *,
    confirmed: bool = True,
) -> FactorChangeNoticeListener:
    addresses = EmailCredentialRepository()
    if confirmed:
        await addresses.save(an_email_credential(confirmed_at=EARLIER))
    return FactorChangeNoticeListener(addresses, mailer, logger)


def test_it_hears_a_factor_enrolled_and_a_factor_removed() -> None:
    assert set(FactorChangeNoticeListener.get_subscribed_events()) == {
        TwoFactorEnrolledEvent,
        TwoFactorRemovedEvent,
    }


async def test_a_factor_enrolled_is_told_to_the_confirmed_address() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer)).on_enrolled(TwoFactorEnrolledEvent(a_user(), "default", "totp"))

    assert mailer.notices == [
        FactorChangeNotice("ada@example.com", "ada", "default", "totp", "enrolled"),
    ]


async def test_an_address_replaced_is_told_rather_than_the_one_replacing_it() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer)).on_enrolled(
        TwoFactorEnrolledEvent(a_user(), "default", "email", replaced_recipient="old@example.com"),
    )

    assert [notice.recipient for notice in mailer.notices] == ["old@example.com"]


async def test_an_address_removed_is_told() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer, confirmed=False)).on_removed(
        TwoFactorRemovedEvent(a_user(), "default", "email", removed_recipient="gone@example.com"),
    )

    assert mailer.notices == [
        FactorChangeNotice("gone@example.com", "ada", "default", "email", "removed"),
    ]


async def test_a_user_with_no_confirmed_address_is_told_nothing() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer, confirmed=False)).on_removed(
        TwoFactorRemovedEvent(a_user(), "default", "totp"),
    )

    assert mailer.notices == []


async def test_a_notice_the_mailer_could_not_send_is_logged_and_the_change_stands() -> None:
    mailer, logger = RecordingAuthCodeMailer(), RecordingLogger()
    mailer.refusing = True

    await (await _listener(mailer, logger)).on_enrolled(
        TwoFactorEnrolledEvent(a_user(), "default", "backup_codes"),
    )

    [record] = logger.records
    assert record.level == Level.ERROR
    assert record.context["provider"] == "backup_codes"


async def test_its_reading_names_only_the_type() -> None:
    assert repr(await _listener(RecordingAuthCodeMailer())) == "FactorChangeNoticeListener()"

"""Telling a user's confirmed address that their second factors changed."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

import pytest
from xtr_event_dispatcher import EventDispatcher
from xtr_logging_contracts import EXCEPTION_KEY, Level
from xtr_security_http.event import FactorChangedEvent

from tests.support.emails import FactorChangeNotice, RecordingAuthCodeMailer
from tests.support.models import EARLIER, an_email_credential
from tests.support.recording_logger import RecordingLogger
from tests.support.sign_in import a_user
from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
from xtr_security_two_factor.event_listener.factor_change_notice_listener import (
    FactorChangeNoticeListener,
)
from xtr_security_two_factor.exception import InvalidConfigurationError
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

if TYPE_CHECKING:
    from xtr_security_core.user.user_interface import UserInterface

pytestmark = pytest.mark.anyio


@final
class _UnconfiguredMailer(AuthCodeMailerInterface):
    """A mailer whose sender the deployment left unset."""

    @override
    async def send_auth_code(
        self,
        recipient: str,
        code: str,
        *,
        lifetime: int,
        user: UserInterface,
        realm: str,
        purpose: str,
    ) -> None:
        raise InvalidConfigurationError('Set "email.sender" to ada@example.com.')

    @override
    async def send_factor_changed(
        self,
        recipient: str,
        *,
        user: UserInterface,
        realm: str,
        provider: str,
        change: str,
    ) -> None:
        raise InvalidConfigurationError('Set "email.sender" to ada@example.com.')


async def _listener(
    mailer: AuthCodeMailerInterface,
    logger: RecordingLogger | None = None,
    *,
    confirmed: bool = True,
) -> FactorChangeNoticeListener:
    addresses = EmailCredentialRepository()
    if confirmed:
        await addresses.save(an_email_credential(confirmed_at=EARLIER))
    return FactorChangeNoticeListener(addresses, mailer, logger)


def test_it_hears_every_change_announced_on_the_shared_event() -> None:
    assert set(FactorChangeNoticeListener.get_subscribed_events()) == {FactorChangedEvent}


async def test_a_factor_enrolled_is_told_to_the_confirmed_address() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer)).on_factor_changed(
        FactorChangedEvent(a_user(), "default", "totp", "enrolled"),
    )

    assert mailer.notices == [
        FactorChangeNotice("ada@example.com", "ada", "default", "totp", "enrolled"),
    ]


async def test_an_address_replaced_is_told_rather_than_the_one_replacing_it() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer)).on_factor_changed(
        FactorChangedEvent(a_user(), "default", "email", "enrolled", "old@example.com"),
    )

    assert [notice.recipient for notice in mailer.notices] == ["old@example.com"]


async def test_an_address_removed_is_told() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer, confirmed=False)).on_factor_changed(
        FactorChangedEvent(a_user(), "default", "email", "removed", "gone@example.com"),
    )

    assert mailer.notices == [
        FactorChangeNotice("gone@example.com", "ada", "default", "email", "removed"),
    ]


async def test_a_user_with_no_confirmed_address_is_told_nothing() -> None:
    mailer = RecordingAuthCodeMailer()

    await (await _listener(mailer, confirmed=False)).on_factor_changed(
        FactorChangedEvent(a_user(), "default", "totp", "removed"),
    )

    assert mailer.notices == []


async def test_a_passkey_announced_by_hand_is_told_to_the_confirmed_address_of_its_realm() -> None:
    mailer = RecordingAuthCodeMailer()
    dispatcher = EventDispatcher()
    dispatcher.add_subscriber(await _listener(mailer))

    _ = await dispatcher.dispatch(FactorChangedEvent(a_user(), "default", "passkey", "enrolled"))

    assert mailer.notices == [
        FactorChangeNotice("ada@example.com", "ada", "default", "passkey", "enrolled"),
    ]


async def test_a_passkey_announced_in_a_realm_holding_no_confirmed_address_is_told_nothing() -> (
    None
):
    mailer = RecordingAuthCodeMailer()
    dispatcher = EventDispatcher()
    dispatcher.add_subscriber(await _listener(mailer))

    _ = await dispatcher.dispatch(FactorChangedEvent(a_user(), "staff", "passkey", "removed"))

    assert mailer.notices == []


async def test_a_notice_the_mailer_could_not_send_is_logged_and_the_change_stands() -> None:
    mailer, logger = RecordingAuthCodeMailer(), RecordingLogger()
    mailer.refusing = True

    await (await _listener(mailer, logger)).on_factor_changed(
        FactorChangedEvent(a_user(), "default", "backup_codes", "enrolled"),
    )

    [record] = logger.records
    assert record.level == Level.ERROR
    assert record.context["provider"] == "backup_codes"


async def test_a_notice_not_sent_is_logged_without_the_address_or_the_transports_words() -> None:
    mailer, logger = RecordingAuthCodeMailer(), RecordingLogger()
    mailer.refusing = True

    await (await _listener(mailer, logger)).on_factor_changed(
        FactorChangedEvent(a_user(), "default", "totp", "enrolled"),
    )

    [record] = logger.records
    assert record.context == {
        "realm": "default",
        "provider": "totp",
        "change": "enrolled",
        "error": "AuthCodeNotSentError",
        "recipient": "a***@e***.com",
    }
    assert EXCEPTION_KEY not in record.context


async def test_a_notice_a_misconfigured_mailer_cannot_send_is_logged_and_fails_nothing() -> None:
    logger = RecordingLogger()

    await (await _listener(_UnconfiguredMailer(), logger)).on_factor_changed(
        FactorChangedEvent(a_user(), "default", "email", "removed", "gone@example.com"),
    )

    [record] = logger.records
    assert (record.context["error"], record.context["recipient"]) == (
        "InvalidConfigurationError",
        "g***@e***.com",
    )
    assert "ada@example.com" not in str(record.context)


async def test_its_reading_names_only_the_type() -> None:
    assert repr(await _listener(RecordingAuthCodeMailer())) == "FactorChangeNoticeListener()"

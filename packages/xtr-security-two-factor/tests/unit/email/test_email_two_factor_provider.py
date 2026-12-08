"""The second step's provider of codes sent by email."""

from __future__ import annotations

import re
from datetime import timedelta
from typing import TYPE_CHECKING, final, override

import pytest
from xtr_security_core.authentication.authentication_method import AuthenticationMethod
from xtr_security_core.exception import AuthenticationError

from tests.support.custom_repositories import (
    ApplicationEmailAuthCodeStore,
    ApplicationEmailCredentialStore,
)
from tests.support.emails import Sending, sending
from tests.support.models import EARLIER, NOW, an_email_credential
from tests.support.sign_in import a_context, a_user
from xtr_security_two_factor.email.email_code_hasher import EmailCodeHasher
from xtr_security_two_factor.email.email_two_factor_provider import EmailTwoFactorProvider
from xtr_security_two_factor.exception import InvalidConfigurationError, ReusedTwoFactorCodeError
from xtr_security_two_factor.provider.two_factor_provider_interface import (
    TwoFactorProviderInterface,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

if TYPE_CHECKING:
    from datetime import datetime

    from xtr_security_two_factor.model.email_auth_code_interface import EmailAuthCodeInterface
    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface

pytestmark = pytest.mark.anyio


@final
class _StaleReads(ApplicationEmailAuthCodeStore):
    """Hands every reader the code read first, as two sign-ins reading at once both get it."""

    def __init__(self) -> None:
        super().__init__()
        self._first: EmailAuthCodeInterface | None = None

    @override
    async def find_active(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
        now: datetime,
    ) -> EmailAuthCodeInterface | None:
        if self._first is None:
            self._first = await super().find_active(realm, user_identifier, purpose, now)
        return self._first


@final
class _ReplacedWhileChecked(ApplicationEmailCredentialStore):
    """Confirms a new address for ada just before a use is recorded, as a request racing would."""

    @override
    async def mark_used(self, credential: EmailCredentialInterface, used_at: datetime) -> None:
        await self.save(an_email_credential("new", recipient="new@example.com"))
        pending = await self.find_pending("default", "ada")
        assert pending is not None
        assert await self.confirm(pending, used_at)
        await super().mark_used(credential, used_at)


async def _confirmed(realm: str = "default") -> EmailCredentialRepository:
    """Return a repository holding ada's confirmed address in ``realm``."""
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential(realm=realm, confirmed_at=EARLIER))
    return credentials


def _provider(
    sent: Sending,
    credentials: EmailCredentialRepository,
    *,
    max_attempts: int = 5,
) -> EmailTwoFactorProvider:
    return EmailTwoFactorProvider(
        credentials,
        sent.codes,
        sent.hasher,
        sent.generator(),
        max_attempts=max_attempts,
        clock=sent.clock,
    )


async def _emailed(sent: Sending, provider: EmailTwoFactorProvider, realm: str = "default") -> str:
    """Prepare ada's sign-in, and return the code she was emailed."""
    await provider.prepare_authentication(a_user(), realm)
    return sent.mailer.sent[-1].code


def test_it_is_a_provider() -> None:
    assert isinstance(_provider(sending(), EmailCredentialRepository()), TwoFactorProviderInterface)


def test_it_is_registered_as_email() -> None:
    assert EmailTwoFactorProvider.ALIAS == "email"


def test_a_proof_of_it_is_a_one_time_password() -> None:
    provider = _provider(sending(), EmailCredentialRepository())

    assert provider.get_authentication_method() == AuthenticationMethod.ONE_TIME_PASSWORD


def test_it_sends_a_code_before_one_is_checked() -> None:
    assert _provider(sending(), EmailCredentialRepository()).needs_preparation() is True


async def test_a_user_with_a_confirmed_address_is_asked_for_a_code() -> None:
    provider = _provider(sending(), await _confirmed())

    assert await provider.begin_authentication(a_context()) is True


async def test_an_address_never_confirmed_asks_for_no_code() -> None:
    credentials = EmailCredentialRepository()
    await credentials.save(an_email_credential())

    assert await _provider(sending(), credentials).begin_authentication(a_context()) is False


async def test_an_address_of_another_realm_asks_for_no_code() -> None:
    provider = _provider(sending(), await _confirmed("admin"))

    assert await provider.begin_authentication(a_context()) is False


async def test_preparing_emails_a_sign_in_code_to_the_confirmed_address() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed())

    await provider.prepare_authentication(a_user(), "default")

    assert [(mail.recipient, mail.purpose) for mail in sent.mailer.sent] == [
        ("ada@example.com", "sign_in"),
    ]


async def test_preparing_a_user_with_no_confirmed_address_sends_nothing() -> None:
    sent = sending()

    await _provider(sent, EmailCredentialRepository()).prepare_authentication(a_user(), "default")

    assert sent.mailer.sent == []


async def test_preparing_too_soon_sends_nothing_fails_nothing_and_keeps_the_live_code() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)

    await provider.prepare_authentication(a_user(), "default")

    assert len(sent.mailer.sent) == 1
    assert await provider.validate_authentication_code(a_user(), code, "default") is True


async def test_preparing_past_the_send_limit_fails_nothing_and_keeps_the_live_code() -> None:
    sent = sending(send_limit=1)
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)
    sent.clock.sleep(120)

    await provider.prepare_authentication(a_user(), "default")

    assert len(sent.mailer.sent) == 1
    assert await provider.validate_authentication_code(a_user(), code, "default") is True


async def test_the_emailed_code_proves_the_factor_once() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)

    assert await provider.validate_authentication_code(a_user(), code, "default") is True
    assert await provider.validate_authentication_code(a_user(), code, "default") is False


async def test_the_code_that_signs_in_records_the_use_on_the_address() -> None:
    sent, credentials = sending(), await _confirmed()
    provider = _provider(sent, credentials)
    code = await _emailed(sent, provider)
    sent.clock.sleep(30)

    _ = await provider.validate_authentication_code(a_user(), code, "default")

    address = await credentials.find("default", "ada")
    assert address is not None
    assert address.get_last_used_at() == sent.clock.now()


async def test_an_address_confirmed_while_the_code_was_checked_stays_the_users() -> None:
    sent, credentials = sending(), _ReplacedWhileChecked()
    await credentials.save(an_email_credential(confirmed_at=EARLIER))
    provider = EmailTwoFactorProvider(
        credentials,
        sent.codes,
        sent.hasher,
        sent.generator(),
        clock=sent.clock,
    )
    code = await _emailed(sent, provider)

    assert await provider.validate_authentication_code(a_user(), code, "default") is True

    address = await credentials.find("default", "ada")
    assert address is not None
    assert (address.get_identifier(), address.get_last_used_at()) == ("new", None)


async def test_the_code_typed_in_groups_proves_it_too() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)

    typed = f" {code[:3]}-{code[3:]} "

    assert await provider.validate_authentication_code(a_user(), typed, "default") is True


async def test_a_wrong_code_is_refused_and_counted_against_the_live_one() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)

    refused = await provider.validate_authentication_code(a_user(), _wrong(code), "default")
    live = await sent.codes.find_active("default", "ada", "sign_in", NOW)

    assert refused is False
    assert live is not None
    assert live.get_attempts() == 1


async def test_the_last_wrong_try_allowed_spends_the_code() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed(), max_attempts=5)
    code = await _emailed(sent, provider)
    for _ in range(5):
        _ = await provider.validate_authentication_code(a_user(), _wrong(code), "default")

    assert await provider.validate_authentication_code(a_user(), code, "default") is False


async def test_a_code_that_ended_is_refused() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)
    sent.clock.sleep(timedelta(minutes=10, seconds=1).total_seconds())

    assert await provider.validate_authentication_code(a_user(), code, "default") is False


async def test_a_code_sent_to_an_address_replaced_since_is_refused() -> None:
    sent = sending()
    credentials = await _confirmed()
    provider = _provider(sent, credentials)
    code = await _emailed(sent, provider)
    await credentials.save(an_email_credential("email-2", recipient="new@example.com"))
    pending = await credentials.find_pending("default", "ada")
    assert pending is not None
    _ = await credentials.confirm(pending, NOW)

    assert await provider.validate_authentication_code(a_user(), code, "default") is False


async def test_a_code_is_checked_in_its_own_realm_only() -> None:
    sent = sending()
    credentials = await _confirmed()
    await credentials.save(an_email_credential("email-admin", realm="admin", confirmed_at=EARLIER))
    provider = _provider(sent, credentials)
    code = await _emailed(sent, provider)

    assert await provider.validate_authentication_code(a_user(), code, "admin") is False


async def test_a_code_of_a_user_whose_address_was_removed_is_refused() -> None:
    sent = sending()
    credentials = await _confirmed()
    provider = _provider(sent, credentials)
    code = await _emailed(sent, provider)
    await credentials.remove_all("default", "ada")

    assert await provider.validate_authentication_code(a_user(), code, "default") is False


async def test_a_code_spent_by_a_sign_in_a_moment_before_is_refused_as_reused() -> None:
    sent = Sending(sending().clock, codes=_StaleReads())
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)
    assert await provider.validate_authentication_code(a_user(), code, "default") is True

    with pytest.raises(ReusedTwoFactorCodeError) as refused:
        _ = await provider.validate_authentication_code(a_user(), code, "default")

    assert isinstance(refused.value, AuthenticationError)


async def test_checking_a_code_with_no_secret_names_the_setting() -> None:
    sent = sending()
    provider = _provider(sent, await _confirmed())
    code = await _emailed(sent, provider)
    unkeyed = EmailTwoFactorProvider(
        await _confirmed(),
        sent.codes,
        EmailCodeHasher(None),
        sent.generator(),
        clock=sent.clock,
    )

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.secret"')):
        _ = await unkeyed.validate_authentication_code(a_user(), code, "default")


def test_its_reading_names_the_tries_a_code_takes() -> None:
    provider = _provider(sending(), EmailCredentialRepository(), max_attempts=3)

    assert repr(provider) == "EmailTwoFactorProvider(max_attempts=3)"


def _wrong(code: str) -> str:
    """Return a code of the same length that is not ``code``: its last digit moved on."""
    return f"{code[:-1]}{(int(code[-1]) + 1) % 10}"

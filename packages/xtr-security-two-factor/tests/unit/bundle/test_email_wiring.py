"""Registering codes sent by email, when the deployment offers them."""

from __future__ import annotations

import re
from typing import Final

import pytest
from xtr_dependency_injection import Kernel
from xtr_dependency_injection.exception import ServiceNotFoundError
from xtr_mailer.bundle import MailerBundle
from xtr_translation.bundle import TranslationBundle
from xtr_translation_contracts import TranslatorInterface

from tests.fixtures.email_settings.environments import (
    DIFFERING_CONTEXT_ENV,
    EMAIL_ENV,
    OWN_MAILER_ENV,
    SECRET_VARIABLE,
    SHARED_SECRET_ENV,
    TRANSLATED_ENV,
    UNTHROTTLED_ENV,
    WITHOUT_MAILER_ENV,
    WITHOUT_STORAGE_ENV,
)
from tests.fixtures.email_settings.services import OwnAuthCodeMailer
from tests.support.emails import SECRET
from tests.support.models import NOW, an_email_credential
from tests.support.sign_in import a_user
from xtr_security_two_factor import (
    AuthCodeMailerInterface,
    CodeGenerator,
    CodeGeneratorInterface,
    EmailCodeHasher,
    EmailCodeResender,
    EmailCredentialRepositoryInterface,
    EmailEnrollment,
    EmailTwoFactorProvider,
    FactorChangeNoticeListener,
    TwoFactorProviderRegistry,
)
from xtr_security_two_factor.bundle import TwoFactorBundle
from xtr_security_two_factor.email.email_send_limiter import EmailSendLimiter
from xtr_security_two_factor.email.mailer import MailerAuthCodeMailer
from xtr_security_two_factor.exception import InvalidConfigurationError

pytestmark = pytest.mark.anyio

_FIXTURE: Final = "tests.fixtures.email_settings"

#: The environments the mailer bundle is not listed in.
_WITHOUT_THE_MAILER: Final = (WITHOUT_MAILER_ENV, OWN_MAILER_ENV)


def _kernel(env: str, environ: dict[str, str] | None = None) -> Kernel:
    """Return a kernel of the fixture's application, built in ``env``."""
    return Kernel(
        _FIXTURE,
        env=env,
        debug=True,
        bundles={
            TwoFactorBundle: {"all": True},
            MailerBundle: {"all": True, **dict.fromkeys(_WITHOUT_THE_MAILER, False)},
            TranslationBundle: {TRANSLATED_ENV: True},
        },
        environ={SECRET_VARIABLE: SECRET} if environ is None else environ,
    )


@pytest.mark.parametrize(
    "service",
    [
        CodeGeneratorInterface,
        AuthCodeMailerInterface,
        EmailCodeResender,
        EmailEnrollment,
        FactorChangeNoticeListener,
    ],
)
async def test_an_application_sending_no_code_by_email_registers_none_of_it(
    service: type[object],
) -> None:
    async with await _kernel("test").boot() as booted:
        with pytest.raises(ServiceNotFoundError):
            _ = await booted.container.get(service)


async def test_an_application_sending_no_code_by_email_has_no_email_provider() -> None:
    async with await _kernel("test").boot() as booted:
        registry = await booted.container.get(TwoFactorProviderRegistry)

    assert "email" not in registry.get_all_providers()


async def test_an_application_sending_codes_by_email_has_the_email_provider() -> None:
    async with await _kernel(EMAIL_ENV).boot() as booted:
        registry = await booted.container.get(TwoFactorProviderRegistry)

    assert isinstance(registry.get_provider("email"), EmailTwoFactorProvider)


async def test_an_application_sending_codes_by_email_sends_them_again_on_asking() -> None:
    async with await _kernel(EMAIL_ENV).boot() as booted:
        resender = await booted.container.get(EmailCodeResender)

    assert isinstance(resender, EmailCodeResender)


async def test_a_codes_send_slot_lasts_the_resend_interval() -> None:
    sent_by = {
        "realm": "default",
        "user_identifier": "ada",
        "purpose": "sign_in",
        "recipient": "ada@example.com",
    }
    async with await _kernel(EMAIL_ENV).boot() as booted:
        limiter = await booted.container.get(EmailSendLimiter)

        claims = [await limiter.claim(**sent_by), await limiter.claim(**sent_by)]

    assert claims == [0, 60]


async def test_sending_a_code_again_builds_no_mailer_before_a_code_is_sent() -> None:
    async with await _kernel(OWN_MAILER_ENV).boot() as booted:
        resender = await booted.container.get(EmailCodeResender)
        credentials = await booted.container.get(EmailCredentialRepositoryInterface)
        await credentials.save(an_email_credential(confirmed_at=NOW))

        assert await resender.masked_recipient(a_user(), "default") == "a***@e***.com"
        assert await resender.available_in(a_user(), "default") == 0


async def test_an_application_sending_codes_by_email_enrols_addresses_and_tells_changes() -> None:
    async with await _kernel(EMAIL_ENV).boot() as booted:
        enrollment = await booted.container.get(EmailEnrollment)
        listener = await booted.container.get(FactorChangeNoticeListener)

    assert repr(enrollment) == "EmailEnrollment(max_attempts=5)"
    assert repr(listener) == "FactorChangeNoticeListener()"


async def test_the_codes_are_sent_through_the_mailer_bundle() -> None:
    async with await _kernel(EMAIL_ENV).boot() as booted:
        generator = await booted.container.get(CodeGeneratorInterface)
        mailer = await booted.container.get(AuthCodeMailerInterface)

    assert isinstance(generator, CodeGenerator)
    assert isinstance(mailer, MailerAuthCodeMailer)
    assert repr(mailer) == "MailerAuthCodeMailer(sender='shop@example.com')"
    assert mailer._translator is None


async def test_with_the_translation_bundle_active_the_emails_are_translated() -> None:
    async with await _kernel(TRANSLATED_ENV).boot() as booted:
        mailer = await booted.container.get(AuthCodeMailerInterface)

    assert isinstance(mailer, MailerAuthCodeMailer)
    assert isinstance(mailer._translator, TranslatorInterface)


async def test_the_application_naming_its_own_mailer_needs_no_mailer_bundle() -> None:
    async with await _kernel(OWN_MAILER_ENV).boot() as booted:
        mailer = await booted.container.get(AuthCodeMailerInterface)
        credentials = await booted.container.get(EmailCredentialRepositoryInterface)
        await credentials.save(an_email_credential(confirmed_at=NOW))
        registry = await booted.container.get(TwoFactorProviderRegistry)
        await registry.get_provider("email").prepare_authentication(a_user(), "default")

    assert isinstance(mailer, OwnAuthCodeMailer)
    assert len(mailer.codes) == 1


def test_codes_by_email_with_nothing_to_send_them_through_are_refused_naming_the_bundle() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        _ = _kernel(WITHOUT_MAILER_ENV).build()

    message = str(refused.value)
    assert "MailerBundle" in message
    assert "xtr-security-two-factor[mailer]" in message


def test_codes_by_email_with_no_storage_to_count_them_in_are_refused() -> None:
    with pytest.raises(InvalidConfigurationError, match="StorageInterface"):
        _ = _kernel(WITHOUT_STORAGE_ENV).build()


def test_codes_by_email_beside_a_step_counting_no_code_are_refused_naming_the_firewall() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        _ = _kernel(UNTHROTTLED_ENV).build()

    assert 'firewall "main"' in str(refused.value)
    assert "throttling=None" in str(refused.value)


def test_codes_by_email_leave_firewalls_sharing_a_context_bound_to_agree() -> None:
    with pytest.raises(InvalidConfigurationError) as refused:
        _ = _kernel(DIFFERING_CONTEXT_ENV).build()

    assert '"pending_lifetime" differs' in str(refused.value)
    assert 'context "shared"' in str(refused.value)


async def test_the_provider_is_built_with_no_secret_and_the_first_code_checked_names_it() -> None:
    async with await _kernel(EMAIL_ENV, {SECRET_VARIABLE: ""}).boot() as booted:
        registry = await booted.container.get(TwoFactorProviderRegistry)
        hasher = await booted.container.get(EmailCodeHasher)

        assert isinstance(registry.get_provider("email"), EmailTwoFactorProvider)
        with pytest.raises(InvalidConfigurationError, match=re.escape('"email.secret"')):
            _ = hasher.hash(
                "123456",
                purpose="sign_in",
                realm="default",
                user_identifier="ada",
                identifier="emailed-1",
            )


async def test_a_secret_the_encryption_keys_hold_too_is_refused_when_first_used() -> None:
    async with await _kernel(SHARED_SECRET_ENV).boot() as booted:
        hasher = await booted.container.get(EmailCodeHasher)

        with pytest.raises(InvalidConfigurationError, match=re.escape('"encryption_keys"')):
            _ = hasher.hash(
                "123456",
                purpose="sign_in",
                realm="default",
                user_identifier="ada",
                identifier="emailed-1",
            )

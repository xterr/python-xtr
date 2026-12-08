"""Emailing a code through the mailer, written from the configured templates."""

from __future__ import annotations

import re
from typing import TYPE_CHECKING, cast, final, override

import pytest
from xtr_mailer import MailerInterface
from xtr_mailer.exception import TransportError
from xtr_mime import Email
from xtr_translation_contracts import TranslatorInterface

from tests.support.sign_in import a_user
from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
from xtr_security_two_factor.email.mailer import MailerAuthCodeMailer
from xtr_security_two_factor.exception import AuthCodeNotSentError, InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import Mapping

    from xtr_mailer import Envelope
    from xtr_mime import RawMessage

pytestmark = pytest.mark.anyio


@final
class _Mailer(MailerInterface):
    """Keeps every email it is handed, rather than sending it."""

    def __init__(self) -> None:
        self.sent: list[Email] = []
        self.refusing = False

    @override
    async def send(self, message: RawMessage, envelope: Envelope | None = None) -> None:
        del envelope
        if self.refusing:
            raise TransportError("Connection refused.")
        self.sent.append(cast("Email", message))


@final
class _Translator(TranslatorInterface):
    """Translates a message by naming the domain it was looked up in, its parameters written in."""

    @override
    def trans(
        self,
        id: str,
        parameters: Mapping[str, object] | None = None,
        domain: str | None = None,
        locale: str | None = None,
    ) -> str:
        del locale
        written = id
        for name, value in (parameters or {}).items():
            written = written.replace(name, str(value))
        return f"{domain}: {written}"

    @override
    def get_locale(self) -> str:
        return "en"


def _mailer_of_codes(
    mailer: _Mailer,
    *,
    sender: str | None = "shop@example.com",
    html_template: str | None = None,
    translator: TranslatorInterface | None = None,
) -> MailerAuthCodeMailer:
    return MailerAuthCodeMailer(
        mailer,
        sender=sender,
        subject="Your code",
        text_template="Your code is %code%, good for %minutes% minutes.",
        html_template=html_template,
        translator=translator,
    )


async def _send(mailer_of_codes: MailerAuthCodeMailer, *, lifetime: int = 600) -> None:
    await mailer_of_codes.send_auth_code(
        "ada@example.com",
        "123456",
        lifetime=lifetime,
        user=a_user(),
        realm="default",
        purpose="sign_in",
    )


def test_it_is_a_mailer_of_codes() -> None:
    assert isinstance(_mailer_of_codes(_Mailer()), AuthCodeMailerInterface)


async def test_the_code_is_emailed_from_the_sender_to_the_recipient() -> None:
    mailer = _Mailer()

    await _send(_mailer_of_codes(mailer))

    email = mailer.sent[0]
    assert [address.get_address() for address in email.get_from()] == ["shop@example.com"]
    assert [address.get_address() for address in email.get_to()] == ["ada@example.com"]
    assert email.get_subject() == "Your code"
    assert email.get_text_body() == "Your code is 123456, good for 10 minutes."
    assert email.get_html_body() is None


async def test_the_minutes_are_rounded_up() -> None:
    mailer = _Mailer()

    await _send(_mailer_of_codes(mailer), lifetime=61)

    assert email_text(mailer) == "Your code is 123456, good for 2 minutes."


async def test_an_html_template_adds_an_html_body() -> None:
    mailer = _Mailer()

    await _send(_mailer_of_codes(mailer, html_template="<p>%code%</p>"))

    assert mailer.sent[0].get_html_body() == "<p>123456</p>"


async def test_with_a_translator_every_template_is_translated_in_the_steps_domain() -> None:
    mailer = _Mailer()

    await _send(_mailer_of_codes(mailer, translator=_Translator()))

    assert mailer.sent[0].get_subject() == "two_factor: Your code"
    assert email_text(mailer) == "two_factor: Your code is 123456, good for 10 minutes."


@pytest.mark.parametrize("sender", [None, ""])
async def test_with_no_sender_the_first_email_names_the_setting(sender: str | None) -> None:
    mailer = _Mailer()

    with pytest.raises(InvalidConfigurationError, match=re.escape('"email.sender"')):
        await _send(_mailer_of_codes(mailer, sender=sender))

    assert mailer.sent == []


def test_its_reading_names_the_sender() -> None:
    assert repr(_mailer_of_codes(_Mailer())) == "MailerAuthCodeMailer(sender='shop@example.com')"


async def test_a_transport_refusing_the_email_is_told_as_a_code_not_sent() -> None:
    mailer = _Mailer()
    mailer.refusing = True

    with pytest.raises(AuthCodeNotSentError) as refused:
        await _send(_mailer_of_codes(mailer))

    assert isinstance(refused.value.__cause__, TransportError)


async def test_a_change_of_the_factors_is_told_from_its_own_templates() -> None:
    mailer = _Mailer()
    mailer_of_codes = MailerAuthCodeMailer(
        mailer,
        sender="shop@example.com",
        subject="Your code",
        text_template="Your code is %code%.",
        notice_subject="Changed",
        notice_text_template="%factor% was %change%.",
        notice_html_template="<p>%factor% was %change%.</p>",
    )

    await mailer_of_codes.send_factor_changed(
        "ada@example.com",
        user=a_user(),
        realm="default",
        provider="totp",
        change="removed",
    )

    email = mailer.sent[0]
    assert [address.get_address() for address in email.get_to()] == ["ada@example.com"]
    assert email.get_subject() == "Changed"
    assert email.get_text_body() == "totp was removed."
    assert email.get_html_body() == "<p>totp was removed.</p>"


async def test_a_change_told_through_a_refusing_transport_is_told_as_not_sent() -> None:
    mailer = _Mailer()
    mailer.refusing = True

    with pytest.raises(AuthCodeNotSentError):
        await _mailer_of_codes(mailer).send_factor_changed(
            "ada@example.com",
            user=a_user(),
            realm="default",
            provider="email",
            change="enrolled",
        )


def email_text(mailer: _Mailer) -> object:
    """Return the text of the one email ``mailer`` was handed."""
    return mailer.sent[0].get_text_body()

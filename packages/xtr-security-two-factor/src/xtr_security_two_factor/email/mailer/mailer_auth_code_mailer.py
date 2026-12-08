"""Emailing a code through the mailer, written from the configured templates."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Final, final, override

from xtr_mailer.exception import TransportError
from xtr_mime import Email
from xtr_translation_contracts import replace_parameters

from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)
from xtr_security_two_factor.exception.two_factor_error import TwoFactorError

if TYPE_CHECKING:
    from xtr_mailer import MailerInterface
    from xtr_security_core.user.user_interface import UserInterface
    from xtr_translation_contracts import TranslatorInterface

__all__ = ["MailerAuthCodeMailer"]

_MINUTE: Final = 60
"""How many seconds a minute of a code's lifetime is."""


@final
class MailerAuthCodeMailer(AuthCodeMailerInterface):
    """Writes the email of a code from the configured templates, and sends it through the mailer.

    The subject, the text and — when one is configured — the HTML are each a
    template: ``%code%`` is replaced with the code, ``%minutes%`` with how
    many minutes it lasts, rounded up. With a translator, each template is a
    key of the ``two_factor`` domain, translated with those parameters; the
    configured text is the key, so a deployment that translates nothing sends
    it as written.

    The email is handed to the mailer, which sends it now or queues it — the
    application's routing decides. The sender is a setting only the
    application can supply, checked where it is used: the first email sent
    names ``email.sender``. A transport refusing the email is reported as
    :class:`~xtr_security_two_factor.exception.AuthCodeNotSentError`, so the
    step answers that the code could not be sent rather than failing the
    request.
    """

    __slots__ = (
        "_html_template",
        "_mailer",
        "_sender",
        "_subject",
        "_text_template",
        "_translator",
    )

    def __init__(  # noqa: PLR0913 -- the mailer, the sender, the three templates and the translator
        self,
        mailer: MailerInterface,
        *,
        sender: str | None,
        subject: str,
        text_template: str,
        html_template: str | None = None,
        translator: TranslatorInterface | None = None,
    ) -> None:
        """Send through ``mailer``, from ``sender``, emails written from these templates.

        Args:
            mailer: Sends the email, or queues it.
            sender: The address the emails are sent from.
            subject: The subject's template.
            text_template: The text's template.
            html_template: The HTML's template, or ``None`` for an email of
                text alone.
            translator: Translates each template, or ``None`` to send it as
                written, its parameters written in.
        """
        self._mailer = mailer
        self._sender = sender
        self._subject = subject
        self._text_template = text_template
        self._html_template = html_template
        self._translator = translator

    @override
    def __repr__(self) -> str:
        """Name the type and the sender; never a code."""
        return f"{type(self).__name__}(sender={self._sender!r})"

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
        """Write the email of ``code`` and hand it to the mailer for ``recipient``.

        Raises:
            InvalidConfigurationError: When ``email.sender`` is unset.
            AuthCodeNotSentError: When the mailer's transport refused the
                email.
        """
        del user, realm, purpose
        sender = self._sender
        # Compared, never tested for truth: an unset sender is None or empty.
        if sender is None or sender == "":
            raise InvalidConfigurationError(
                "The codes are emailed from an address the application must supply, and none is "
                'set: set "email.sender" in TwoFactorConfig.',
            )
        parameters = {"%code%": code, "%minutes%": str(math.ceil(lifetime / _MINUTE))}
        email = (
            Email()
            .from_(sender)
            .to(recipient)
            .subject(self._written(self._subject, parameters))
            .text(self._written(self._text_template, parameters))
        )
        if self._html_template is not None:
            email = email.html(self._written(self._html_template, parameters))
        try:
            await self._mailer.send(email)
        except TransportError as error:
            raise AuthCodeNotSentError(
                "The email carrying a second-factor code could not be sent: the mailer's "
                "transport refused it.",
            ) from error

    def _written(self, template: str, parameters: dict[str, str]) -> str:
        """Return ``template`` translated when possible, ``parameters`` written in."""
        if self._translator is None:
            return replace_parameters(template, parameters)
        return self._translator.trans(template, parameters, TwoFactorError.TRANSLATION_DOMAIN)

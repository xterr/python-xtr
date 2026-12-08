"""Making a code, keeping it as a keyed hash, and emailing it."""

from __future__ import annotations

import secrets
from datetime import timedelta
from typing import TYPE_CHECKING, cast, final, override

from xtr_clock import SystemClock
from xtr_logging_contracts import NullLogger

from xtr_security_two_factor.event.email_code_sent_event import EmailCodeSentEvent
from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode

from ._failure_report import failure_report
from .code_generator_interface import CodeGeneratorInterface

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_event_dispatcher_contracts import EventDispatcherInterface
    from xtr_logging_contracts import LoggerInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.abstract_email_auth_code import AbstractEmailAuthCode
    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface
    from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
        EmailAuthCodeRepositoryInterface,
    )

    from .auth_code_mailer_interface import AuthCodeMailerInterface
    from .email_code_hasher import EmailCodeHasher
    from .email_send_limiter import EmailSendLimiter

__all__ = ["CodeGenerator"]


@final
class CodeGenerator(CodeGeneratorInterface):
    """Makes a code of random digits, keeps its keyed hash, and emails it.

    A code is drawn from the operating system's random source, every one of
    its digits as likely as any other, and written zero-padded to its length.
    Its send slot is claimed first — one code per resend interval, a claim
    only one caller wins — so two asking at once never both send. The code is
    handed to the mailer, counted under the limits on the codes sent, then
    kept, as the keyed hash the hasher makes of it and of what it is for —
    keeping it spends the one sent before for the same purpose — then
    announced without the code.

    A mailer that cannot send it — its transport refusing,
    :class:`~xtr_security_two_factor.exception.AuthCodeNotSentError` — leaves
    nothing kept, nothing counted against the limits and nothing announced,
    and the code sent before stays the live one; its send slot stays used, so
    a failing mailer is not asked again before the interval passes. A code
    that went out and could not be kept is answered the same way: it would
    never be accepted. Either is logged — the error's type and the address
    masked, never the address or the transport's own words — and raised for
    the caller to answer.

    Two things hold a code back, each answered with the seconds to wait rather
    than an error, so a sign-in owing a code is never failed by them: its send
    slot is taken, or a limit on the codes sent refuses another. Nothing is
    kept then, and the code sent before keeps working.
    """

    __slots__ = (
        "_auth_code_mailer",
        "_clock",
        "_code_class",
        "_digits",
        "_email_auth_code_repository",
        "_email_code_hasher",
        "_email_send_limiter",
        "_event_dispatcher",
        "_lifetime",
        "_logger",
    )

    def __init__(  # noqa: PLR0913 -- what keeps, hashes, sends, counts, announces and logs a code, and its shape
        self,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        email_code_hasher: EmailCodeHasher,
        auth_code_mailer: AuthCodeMailerInterface,
        email_send_limiter: EmailSendLimiter,
        event_dispatcher: EventDispatcherInterface,
        *,
        digits: int = 6,
        lifetime: int = 600,
        code_class: type[AbstractEmailAuthCode] = EmailAuthCode,
        clock: ClockInterface | None = None,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Send codes of ``digits`` digits lasting ``lifetime`` seconds through these.

        Args:
            email_auth_code_repository: Where a code is kept.
            email_code_hasher: Makes the keyed hash a code is kept as.
            auth_code_mailer: Writes and sends the email.
            email_send_limiter: Holds a code back while its send slot is taken
                or past a limit, and counts the codes sent.
            event_dispatcher: Where a code sent is announced.
            digits: How many digits a code has.
            lifetime: How many seconds a code lasts.
            code_class: The class a kept code is created as.
            clock: The reader of the instant a code is sent at; the system
                clock when left out.
            logger: Where a code that could not be sent or kept is reported;
                nowhere when left out.
        """
        self._email_auth_code_repository = email_auth_code_repository
        self._email_code_hasher = email_code_hasher
        self._auth_code_mailer = auth_code_mailer
        self._email_send_limiter = email_send_limiter
        self._event_dispatcher = event_dispatcher
        self._digits = digits
        self._lifetime = lifetime
        self._code_class = code_class
        self._clock: ClockInterface = clock if clock is not None else SystemClock()
        self._logger: LoggerInterface = logger if logger is not None else NullLogger()

    @override
    def __repr__(self) -> str:
        """Name the type and the shape of the codes."""
        return f"{type(self).__name__}(digits={self._digits}, lifetime={self._lifetime})"

    @override
    async def generate_and_send(
        self,
        user: UserInterface,
        credential: EmailCredentialInterface,
        purpose: str,
    ) -> int:
        """Send ``user`` a fresh code for ``purpose``, unless something holds it back.

        Returns:
            ``0`` when the code was sent; otherwise how many seconds must
            pass before one may be.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
            AuthCodeNotSentError: When the mailer could not send the email, or
                the code sent could not be kept: the code sent before stays
                the live one.
        """
        realm, user_identifier = credential.get_realm(), credential.get_user_identifier()
        recipient = credential.get_recipient()
        counted = {
            "realm": realm,
            "user_identifier": user_identifier,
            "purpose": purpose,
            "recipient": recipient,
        }
        waited = await self._email_send_limiter.claim(**counted)
        if waited:
            return waited
        now = self._clock.now()
        code = f"{secrets.randbelow(cast('int', 10**self._digits)):0{self._digits}d}"
        identifier = secrets.token_hex(16)
        expires_at = now + timedelta(seconds=self._lifetime)
        try:
            await self._auth_code_mailer.send_auth_code(
                recipient,
                code,
                lifetime=self._lifetime,
                user=user,
                realm=realm,
                purpose=purpose,
            )
        except AuthCodeNotSentError as error:
            self._report(
                "The email carrying a second-factor code could not be sent.",
                error,
                realm,
                purpose,
                recipient,
            )
            raise
        await self._email_send_limiter.count_sent(**counted)
        kept = self._code_class(
            identifier,
            realm,
            user_identifier,
            credential_identifier=credential.get_identifier(),
            purpose=purpose,
            code_hash=self._email_code_hasher.hash(
                code,
                purpose=purpose,
                realm=realm,
                user_identifier=user_identifier,
                identifier=identifier,
            ),
            sent_at=now,
            expires_at=expires_at,
        )
        try:
            await self._email_auth_code_repository.issue(kept)
        except Exception as error:
            self._report(
                "A second-factor code was emailed but could not be kept.",
                error,
                realm,
                purpose,
                recipient,
            )
            raise AuthCodeNotSentError(
                "A second-factor code was emailed but could not be kept, so it would never be "
                "accepted.",
            ) from error
        _ = await self._event_dispatcher.dispatch(
            EmailCodeSentEvent(user, realm, purpose, recipient, expires_at),
        )
        return 0

    @override
    async def available_in(self, credential: EmailCredentialInterface, purpose: str) -> int:
        """Return how many seconds must pass before a code for ``purpose`` may be sent.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
        """
        return await self._email_send_limiter.available_in(
            realm=credential.get_realm(),
            user_identifier=credential.get_user_identifier(),
            purpose=purpose,
            recipient=credential.get_recipient(),
        )

    def _report(
        self,
        message: str,
        error: BaseException,
        realm: str,
        purpose: str,
        recipient: str,
    ) -> None:
        """Log ``message``, with the error's type and the address masked, and no more."""
        self._logger.error(
            message,
            {"realm": realm, "purpose": purpose, **failure_report(error, recipient)},
        )

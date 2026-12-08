"""Making a code, keeping it as a keyed hash, and emailing it."""

from __future__ import annotations

import math
import secrets
from datetime import timedelta
from typing import TYPE_CHECKING, cast, final, override

from xtr_clock import SystemClock
from xtr_logging_contracts import EXCEPTION_KEY, NullLogger

from xtr_security_two_factor.event.email_code_sent_event import EmailCodeSentEvent
from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode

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
    It is handed to the mailer first, then kept, as the keyed hash the hasher
    makes of it and of what it is for — keeping it spends the one sent before
    for the same purpose — then announced without the code. Kept only once
    its email left: a mailer that cannot send it — its transport refusing,
    :class:`~xtr_security_two_factor.exception.AuthCodeNotSentError` — leaves
    nothing kept and nothing announced, and the code sent before stays the
    live one. The refusal is logged and raised for the caller to answer.

    Two things hold a code back, each answered with the seconds to wait rather
    than an error, so a sign-in owing a code is never failed by them: the last
    code of the purpose went out less than ``resend_interval`` ago, or a
    limit on the codes sent refuses another. Nothing is kept then, and the code
    sent before keeps working.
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
        "_resend_interval",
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
        resend_interval: int = 60,
        code_class: type[AbstractEmailAuthCode] = EmailAuthCode,
        clock: ClockInterface | None = None,
        logger: LoggerInterface | None = None,
    ) -> None:
        """Send codes of ``digits`` digits lasting ``lifetime`` seconds through these.

        Args:
            email_auth_code_repository: Where a code is kept, and the last one
                sent read.
            email_code_hasher: Makes the keyed hash a code is kept as.
            auth_code_mailer: Writes and sends the email.
            email_send_limiter: Counts the codes sent, and refuses past a limit.
            event_dispatcher: Where a code sent is announced.
            digits: How many digits a code has.
            lifetime: How many seconds a code lasts.
            resend_interval: How many seconds must pass between two codes
                sent for one purpose.
            code_class: The class a kept code is created as.
            clock: The reader of the instant a code is sent at; the system
                clock when left out.
            logger: Where an email the mailer could not send is reported;
                nowhere when left out.
        """
        self._email_auth_code_repository = email_auth_code_repository
        self._email_code_hasher = email_code_hasher
        self._auth_code_mailer = auth_code_mailer
        self._email_send_limiter = email_send_limiter
        self._event_dispatcher = event_dispatcher
        self._digits = digits
        self._lifetime = lifetime
        self._resend_interval = resend_interval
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
        """Send ``user`` a fresh code for ``purpose``, unless it is too soon.

        Returns:
            ``0`` when the code was sent; otherwise how many seconds must
            pass before one may be.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
            AuthCodeNotSentError: When the mailer could not send the email:
                nothing is kept, and the code sent before stays the live one.
        """
        realm, user_identifier = credential.get_realm(), credential.get_user_identifier()
        recipient = credential.get_recipient()
        now = self._clock.now()
        last = await self._email_auth_code_repository.find_last(realm, user_identifier, purpose)
        if last is not None:
            elapsed = now.timestamp() - last.get_sent_at().timestamp()
            waited = math.ceil(self._resend_interval - elapsed)
            if waited > 0:
                return waited
        waited = await self._email_send_limiter.consume(
            realm=realm,
            user_identifier=user_identifier,
            purpose=purpose,
            recipient=recipient,
        )
        if waited:
            return waited
        code = f"{secrets.randbelow(cast('int', 10**self._digits)):0{self._digits}d}"
        identifier = secrets.token_hex(16)
        expires_at = now + timedelta(seconds=self._lifetime)
        code_hash = self._email_code_hasher.hash(
            code,
            purpose=purpose,
            realm=realm,
            user_identifier=user_identifier,
            identifier=identifier,
        )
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
            self._logger.error(  # noqa: TRY400 -- the logging contract has no exception(); the error rides the context
                "The email carrying a second-factor code could not be sent; the code sent before "
                "stays the live one.",
                {"realm": realm, "purpose": purpose, EXCEPTION_KEY: error},
            )
            raise
        await self._email_auth_code_repository.issue(
            self._code_class(
                identifier,
                realm,
                user_identifier,
                credential_identifier=credential.get_identifier(),
                purpose=purpose,
                code_hash=code_hash,
                sent_at=now,
                expires_at=expires_at,
            ),
        )
        _ = await self._event_dispatcher.dispatch(
            EmailCodeSentEvent(user, realm, purpose, recipient, expires_at),
        )
        return 0

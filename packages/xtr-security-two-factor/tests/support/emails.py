"""What the codes sent by email are built over in a test: a secret, a mailer, limits, a clock.

Nothing here is a double but the mailer, which writes down each code instead of
mailing it: the repositories are the in-process ones, the limits count in the
rate limiter's in-process storage, and the clock is frozen where a test puts it.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import MockClock
from xtr_rate_limiter import InMemoryStorage, LimiterConfig, RateLimiterFactory

from tests.support.announcements import Announcements
from tests.support.models import NOW
from xtr_security_two_factor.email.auth_code_mailer_interface import AuthCodeMailerInterface
from xtr_security_two_factor.email.code_generator import CodeGenerator
from xtr_security_two_factor.email.email_code_hasher import EmailCodeHasher
from xtr_security_two_factor.email.email_send_limiter import EmailSendLimiter
from xtr_security_two_factor.event.email_code_sent_event import EmailCodeSentEvent
from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError
from xtr_security_two_factor.repository.in_memory.email_auth_code_repository import (
    EmailAuthCodeRepository,
)

if TYPE_CHECKING:
    from xtr_logging_contracts import LoggerInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
        EmailAuthCodeRepositoryInterface,
    )

__all__ = [
    "OTHER_SECRET",
    "SECRET",
    "EmailedCode",
    "FactorChangeNotice",
    "RecordingAuthCodeMailer",
    "Sending",
    "a_send_limiter",
    "sending",
]

#: The secret the codes of these tests are hashed with: 32 bytes and more.
SECRET: Final = "email-secret-of-the-tests-32-bytes"

#: Another secret, as long: what a secret is replaced with.
OTHER_SECRET: Final = "another-email-secret-32-bytes-long"


@final
@dataclass(frozen=True, slots=True)
class EmailedCode:
    """One email of a code, as the mailer was handed it."""

    recipient: str
    code: str
    lifetime: int
    user_identifier: str
    realm: str
    purpose: str


@final
@dataclass(frozen=True, slots=True)
class FactorChangeNotice:
    """One email telling a change of a user's factors, as the mailer was handed it."""

    recipient: str
    user_identifier: str
    realm: str
    provider: str
    change: str


@final
class RecordingAuthCodeMailer(AuthCodeMailerInterface):
    """Writes down every code it is asked to email, in order, rather than mailing it.

    Told to refuse, it raises what a transport refusing the email makes a
    mailer raise, and writes nothing down.
    """

    def __init__(self) -> None:
        self.sent: list[EmailedCode] = []
        self.notices: list[FactorChangeNotice] = []
        self.refusing = False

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
        if self.refusing:
            raise AuthCodeNotSentError("The transport refused the email.")
        self.sent.append(
            EmailedCode(recipient, code, lifetime, user.get_user_identifier(), realm, purpose),
        )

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
        if self.refusing:
            raise AuthCodeNotSentError("The transport refused the email.")
        self.notices.append(
            FactorChangeNotice(recipient, user.get_user_identifier(), realm, provider, change),
        )


def a_send_limiter(
    clock: MockClock,
    *,
    send_limit: int = 5,
    recipient_send_limit: int = 3,
    secret: str = SECRET,
) -> EmailSendLimiter:
    """Return hourly limits: ``send_limit`` codes a user, ``recipient_send_limit`` an address."""
    storage = InMemoryStorage(clock)
    return EmailSendLimiter(
        RateLimiterFactory(
            "two_factor_email_send",
            LimiterConfig("fixed_window", limit=send_limit, interval="1 hour"),
            storage,
            clock=clock,
        ),
        RateLimiterFactory(
            "two_factor_email_recipient_send",
            LimiterConfig("fixed_window", limit=recipient_send_limit, interval="1 hour"),
            storage,
            clock=clock,
        ),
        secret,
        clock=clock,
    )


@final
@dataclass(slots=True)
class Sending:
    """A sender of codes and everything it is built over, for a test to read."""

    clock: MockClock
    codes: EmailAuthCodeRepositoryInterface = field(default_factory=EmailAuthCodeRepository)
    hasher: EmailCodeHasher = field(default_factory=lambda: EmailCodeHasher(SECRET))
    mailer: RecordingAuthCodeMailer = field(default_factory=RecordingAuthCodeMailer)
    announcements: Announcements = field(default_factory=lambda: Announcements(EmailCodeSentEvent))
    send_limit: int = 5

    def generator(
        self,
        *,
        digits: int = 6,
        resend_interval: int = 60,
        logger: LoggerInterface | None = None,
    ) -> CodeGenerator:
        """Return the sender of codes over this, sending codes of ``digits`` digits."""
        return CodeGenerator(
            self.codes,
            self.hasher,
            self.mailer,
            a_send_limiter(self.clock, send_limit=self.send_limit),
            self.announcements.dispatcher,
            digits=digits,
            resend_interval=resend_interval,
            clock=self.clock,
            logger=logger,
        )


def sending(*, send_limit: int = 5) -> Sending:
    """Return a sender of codes on a clock frozen at :data:`~tests.support.models.NOW`."""
    return Sending(MockClock(NOW), send_limit=send_limit)

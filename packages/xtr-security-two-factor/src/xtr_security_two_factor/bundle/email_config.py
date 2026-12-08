"""Codes sent by email as a second factor, described as inert data."""

from __future__ import annotations

# The kernel reads a bundle configuration's annotations at runtime, so the
# mailer's interface cannot hide under TYPE_CHECKING.
from dataclasses import dataclass, field
from typing import Final

from xtr_security_two_factor.email.auth_code_mailer_interface import (
    AuthCodeMailerInterface,  # noqa: TC001 -- a bundle config: its annotations are read at runtime
)
from xtr_security_two_factor.exception.invalid_configuration_error import (
    InvalidConfigurationError,
)

from .email_send_limit_config import EmailSendLimitConfig

__all__ = ["EmailConfig"]

_MIN_DIGITS: Final = 6
"""The shortest code sent: six digits, a million to guess among."""

_MAX_DIGITS: Final = 8
"""The longest code sent: still one a user types from an email at a glance."""


@dataclass(frozen=True, slots=True)
class EmailConfig:
    """Whether users may prove the second factor with a code sent to their email address.

    Off unless switched on: an application asks for the factors it offers.
    Switched on, the bundle registers the provider ``email`` and what it is
    built over — the users' addresses and the codes sent to them, kept by the
    persistence, and the sender of the codes, which needs the mailer bundle —
    and refuses a firewall step that does not count the codes submitted
    (``throttling=None``): the throttle is what bounds the guesses across
    codes.

    Email is not an out-of-band authenticator: whoever reads the mailbox holds
    the factor. It is meant for low-assurance step-up and for recovery.

    A code is stored as a keyed hash: an HMAC-SHA256 under ``secret``, of
    the code and what it was sent for, so a copy of the store hands nobody a
    code. The secret is the application's to supply, never generated, 32 bytes
    at least, and distinct from every other secret of the step; a tuple
    replaces it without losing a code in flight — the first signs, every one
    verifies. Checked where it is used: the step builds and boots without it,
    and the first code sent or checked names ``email.secret``.

    Attributes:
        enabled: Whether the factor is offered.
        notify_factor_changes: Whether a change of the user's factors is told
            to their confirmed address.
        send_limit: How many codes one user may be sent in a window, for each
            thing a code is sent for, on top of ``resend_interval``.
        recipient_send_limit: How many enrolment codes one address may be sent
            in a window, whoever asks — so an enrolment cannot be used to mail
            a stranger.
        secret: The secret the codes are hashed with where they are stored.
            Left out of the configuration's text form.
        digits: How many digits a code has, six to eight.
        lifetime: How many seconds a code lasts.
        max_attempts: How many wrong codes a code takes before it is spent;
            the account's throttling applies besides.
        resend_interval: How many seconds must pass between two codes sent for
            one thing, one at least: the send slot it opens is what lets one
            code at a time go out, two requests at once sending one email.
            Within one process that holds as it is; across several, the lock
            bundle (xtr-lock) is what makes the slot and the limits hold.
        sender: The address the emails are sent from. Checked where it is
            used: the first email sent names ``email.sender``.
        subject: The subject of the email, translated in the ``two_factor``
            domain when a translator is active.
        text_template: The text of the email, the code written in for
            ``%code%`` and the minutes it lasts for ``%minutes%``, translated
            as the subject is. A configuration string names a container
            parameter between percent signs, so each is written escaped:
            ``%%code%%``, ``%%minutes%%``.
        html_template: The HTML of the email beside the text, written in and
            translated — and escaped — as the text is; none when ``None``.
        notice_subject: The subject of the email telling a change of the
            user's factors, translated as the subject is.
        notice_text_template: Its text, the factor that changed written in for
            ``%factor%`` — ``totp``, ``email``, ``backup_codes`` — and
            what happened to it for ``%change%`` — ``enrolled``,
            ``removed`` — escaped as ``text_template`` is.
        notice_html_template: Its HTML beside the text; none when ``None``.
        mailer: The application's own class sending the codes, in place of the
            shipped one — the container builds it.

    Raises:
        InvalidConfigurationError: When the digits are out of range, the
            lifetime, the tries or the resend interval are not positive, or
            ``mailer`` names something that is not a class.
    """

    enabled: bool = False
    notify_factor_changes: bool = True
    send_limit: EmailSendLimitConfig = field(default_factory=lambda: EmailSendLimitConfig(5))
    recipient_send_limit: EmailSendLimitConfig = field(
        default_factory=lambda: EmailSendLimitConfig(3),
    )
    secret: str | tuple[str, ...] | None = field(default=None, repr=False)
    digits: int = 6
    lifetime: int = 600
    max_attempts: int = 5
    resend_interval: int = 60
    sender: str | None = None
    subject: str = "Your verification code"
    text_template: str = "Your verification code is %%code%%. It expires in %%minutes%% minutes."
    html_template: str | None = None
    notice_subject: str = "A change to your sign-in"
    notice_text_template: str = (
        "The second factors of your account changed (%%factor%%: %%change%%). If you did not "
        "make this change, sign in and secure your account."
    )
    notice_html_template: str | None = None
    mailer: type[AuthCodeMailerInterface] | None = None

    def __post_init__(self) -> None:
        """Refuse a code, a lifetime or a limit the step could not honour."""
        # A list of secrets reads as the tuple it stands for: the configuration
        # is frozen, and so is what it holds.
        if isinstance(self.secret, list):
            object.__setattr__(self, "secret", tuple(self.secret))
        if not _MIN_DIGITS <= self.digits <= _MAX_DIGITS:
            raise InvalidConfigurationError(
                f'The setting "email.digits" is {self.digits}; a code has {_MIN_DIGITS} to '
                f"{_MAX_DIGITS} digits.",
            )
        for setting, value in (("lifetime", self.lifetime), ("max_attempts", self.max_attempts)):
            if value < 1:
                raise InvalidConfigurationError(
                    f'The setting "email.{setting}" is {value}; it must be at least 1.',
                )
        if self.resend_interval < 1:
            raise InvalidConfigurationError(
                f'The setting "email.resend_interval" is {self.resend_interval}; it must be at '
                "least 1 second: its send slot is what lets one code at a time go out.",
            )
        if self.mailer is not None and not isinstance(self.mailer, type):  # pyright: ignore[reportUnnecessaryIsInstance] -- the annotation is not checked where the configuration is written
            raise InvalidConfigurationError(
                'The setting "email.mailer" must name a class of the application\'s own, which '
                f"the container builds; it names {self.mailer!r}.",
            )

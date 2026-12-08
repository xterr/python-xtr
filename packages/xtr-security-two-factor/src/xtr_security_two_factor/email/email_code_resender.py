"""Sending a pending sign-in's emailed code again, on the user's asking."""

from __future__ import annotations

import math
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock

from xtr_security_two_factor.exception.auth_code_not_sent_error import AuthCodeNotSentError
from xtr_security_two_factor.model.email_auth_code_purpose import EmailAuthCodePurpose

from ._masked_recipient import masked_recipient
from .email_resend_result import EmailResendResult

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_security_core.user.user_interface import UserInterface

    from xtr_security_two_factor.model.email_credential_interface import EmailCredentialInterface
    from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
        EmailAuthCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )

    from .code_generator_interface import CodeGeneratorInterface

__all__ = ["EmailCodeResender"]

_SIGN_IN: Final = EmailAuthCodePurpose.SIGN_IN
"""The purpose of every code this sends again."""


@final
class EmailCodeResender:
    """Sends a pending sign-in's code again, and tells how long until it may be.

    An email gets lost, lands in a spam folder, or takes longer than the user
    waits: the code form offers to send the code again, and this is what it
    asks. A code sent again is a fresh one, sent to the address the user
    confirmed, and it spends the one sent before — one live sign-in code per
    user. It goes through the same sender every code goes through, so the wait
    between two codes and the limits on how many are sent hold for it too:
    asked too soon, it sends nothing and says how long to wait, and the code
    sent before stays the live one. So it does when the mailer cannot send the
    email.

    The page showing the form reads, from here too, how long until a code may
    be sent again and where the code went — the address masked, since the
    sign-in asking has proven a password and nothing more. Public: an
    application writing its own route sends a code again through it.
    """

    __slots__ = (
        "_clock",
        "_code_generator",
        "_email_auth_code_repository",
        "_email_credential_repository",
        "_resend_interval",
    )

    def __init__(
        self,
        email_credential_repository: EmailCredentialRepositoryInterface,
        email_auth_code_repository: EmailAuthCodeRepositoryInterface,
        code_generator: CodeGeneratorInterface,
        *,
        resend_interval: int = 60,
        clock: ClockInterface | None = None,
    ) -> None:
        """Send codes again through ``code_generator``, to the addresses kept here.

        Args:
            email_credential_repository: Where the users' confirmed addresses
                are read.
            email_auth_code_repository: Where the last code sent is read, to
                tell how long until another may be.
            code_generator: Sends the fresh code.
            resend_interval: How many seconds must pass between two codes —
                the sender's own setting, read here to tell the wait before
                anything is asked.
            clock: The reader of the instant a wait is measured from; the
                system clock when left out.
        """
        self._email_credential_repository = email_credential_repository
        self._email_auth_code_repository = email_auth_code_repository
        self._code_generator = code_generator
        self._resend_interval = resend_interval
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    @override
    def __repr__(self) -> str:
        """Name the type and the wait between two codes."""
        return f"{type(self).__name__}(resend_interval={self._resend_interval})"

    async def resend(self, user: UserInterface, realm: str) -> EmailResendResult:
        """Send ``user`` a fresh sign-in code at their confirmed address in ``realm``.

        Raises:
            InvalidConfigurationError: When ``email.secret`` or
                ``email.sender`` is missing or unusable.
        """
        credential = await self._confirmed(user, realm)
        if credential is None:
            return EmailResendResult(sent=False)
        try:
            waited = await self._code_generator.generate_and_send(user, credential, _SIGN_IN)
        except AuthCodeNotSentError:
            return EmailResendResult(sent=False, send_failed=True)
        return EmailResendResult(sent=waited == 0, retry_after=waited)

    async def available_in(self, user: UserInterface, realm: str) -> int:
        """Return how many seconds must pass before a code may be sent again; ``0`` for none.

        Only the wait between two codes is told: a limit on the codes sent is
        learned by asking, as it counts the asking.
        """
        last = await self._email_auth_code_repository.find_last(
            realm,
            user.get_user_identifier(),
            _SIGN_IN,
        )
        if last is None:
            return 0
        elapsed = self._clock.now().timestamp() - last.get_sent_at().timestamp()
        return max(0, math.ceil(self._resend_interval - elapsed))

    async def masked_recipient(self, user: UserInterface, realm: str) -> str | None:
        """Return the confirmed address of ``user`` in ``realm``, masked; ``None`` without one."""
        credential = await self._confirmed(user, realm)
        return None if credential is None else masked_recipient(credential.get_recipient())

    async def _confirmed(self, user: UserInterface, realm: str) -> EmailCredentialInterface | None:
        """Return the user's address in ``realm`` when it is confirmed, ``None`` otherwise."""
        credential = await self._email_credential_repository.find(realm, user.get_user_identifier())
        return credential if credential is not None and credential.is_confirmed() else None

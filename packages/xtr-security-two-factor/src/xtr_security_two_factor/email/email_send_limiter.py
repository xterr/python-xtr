"""Holding back the codes sent by email: the wait between two, and the limits on how many."""

from __future__ import annotations

import base64
import hmac
import json
import math
from hashlib import sha256
from typing import TYPE_CHECKING, Final, final, override

from xtr_clock import SystemClock

from xtr_security_two_factor.model.email_auth_code_purpose import EmailAuthCodePurpose

from ._email_secrets import NO_OTHER_SECRETS, email_secrets_of

if TYPE_CHECKING:
    from collections.abc import Mapping, Sequence

    from xtr_clock import ClockInterface
    from xtr_rate_limiter import LimiterInterface, RateLimiterFactoryInterface

__all__ = ["EmailSendLimiter"]

_DOMAIN: Final = "two_factor_email_send|v1|"
"""What every counting key starts with, so no other keyed hash made with the secret is one."""

_KEY_ALPHABET: Final = str.maketrans("/+", "._")
"""The base64 alphabet's wire-unsafe pair, replaced with characters a key can carry."""


@final
class EmailSendLimiter:
    """Holds a code back while the last one is too recent, or while too many were sent.

    Three counts, each kept per realm, user and purpose but the last:

    - the send slot: one code per ``resend_interval``, claimed before the email
      is handed to the mailer — a claim only one caller wins, so two asking at
      once never both send, and a send the mailer refuses still uses the slot,
      so a failing mailer is not asked again at once;
    - the user's limit — so whoever holds a password cannot have the step mail
      without end;
    - for an enrolment code, the address's limit too, whoever asks — so an
      enrolment cannot be used to mail a stranger. The address is counted as a
      mailbox receives it: lower-cased, and a ``+tag`` of its local part
      dropped, so spelling it otherwise buys no fresh count.

    The two limits count the codes that went out, after they did: a send the
    mailer refused costs neither, and the user's limit is weighed before the
    address's, so a send the user's limit holds back costs the address
    nothing. The send slot keeps the counting of one user's codes to one send
    at a time; two users enrolling one address at the same instant may each be
    counted past its limit by one.

    The counting keys are keyed digests made with the first of the email
    secrets — the same secrets the codes are hashed with, under a domain of
    their own — so the store a count lives in learns no user and no address.
    The secrets are checked the first time a send is weighed.
    """

    __slots__ = (
        "_clock",
        "_other_secrets",
        "_recipient_send_limiter_factory",
        "_resend_limiter_factory",
        "_secret",
        "_send_limiter_factory",
        "_signing_secret",
    )

    def __init__(  # noqa: PLR0913 -- the three counts, the secret, the secrets it must not be, and the clock
        self,
        resend_limiter_factory: RateLimiterFactoryInterface,
        send_limiter_factory: RateLimiterFactoryInterface,
        recipient_send_limiter_factory: RateLimiterFactoryInterface,
        secret: str | Sequence[str] | None,
        *,
        other_secrets: Mapping[str, Sequence[str]] = NO_OTHER_SECRETS,
        clock: ClockInterface | None = None,
    ) -> None:
        """Hold codes back under the three counts, with keys made with ``secret``.

        Args:
            resend_limiter_factory: Hands out the limiter of the send slot: one
                code per resend interval.
            send_limiter_factory: Hands out the limiter a user's codes of one
                purpose count under.
            recipient_send_limiter_factory: Hands out the limiter an address's
                enrolment codes count under.
            secret: What ``email.secret`` holds; the first of several makes
                the keys.
            other_secrets: The secrets the step's other settings hold, by
                setting name, none of which the email secret may be.
            clock: The reader of the instant a wait is measured from; the
                system clock when left out.
        """
        self._resend_limiter_factory = resend_limiter_factory
        self._send_limiter_factory = send_limiter_factory
        self._recipient_send_limiter_factory = recipient_send_limiter_factory
        self._secret = secret
        self._other_secrets = other_secrets
        self._clock: ClockInterface = clock if clock is not None else SystemClock()
        self._signing_secret: str | None = None

    @override
    def __repr__(self) -> str:
        """Name the type; never a secret."""
        return f"{type(self).__name__}()"

    async def claim(
        self,
        *,
        realm: str,
        user_identifier: str,
        purpose: str,
        recipient: str,
    ) -> int:
        """Claim the send slot of a code about to be sent, unless something holds it back.

        Returns:
            ``0`` when the slot is the caller's and the code may be sent;
            otherwise how many seconds must pass before one may, and nothing
            was claimed.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
        """
        for limiter in self._limits_of(realm, user_identifier, purpose, recipient):
            waited = await self._wait_of(limiter)
            if waited:
                return waited
        slot = await self._slot_of(realm, user_identifier, purpose).consume()
        if slot.is_accepted():
            return 0
        return max(1, self._seconds_until(slot.retry_after.timestamp()))

    async def count_sent(
        self,
        *,
        realm: str,
        user_identifier: str,
        purpose: str,
        recipient: str,
    ) -> None:
        """Count a code that went out under the user's limit, and the address's for enrolment."""
        for limiter in self._limits_of(realm, user_identifier, purpose, recipient):
            _ = await limiter.consume()

    async def available_in(
        self,
        *,
        realm: str,
        user_identifier: str,
        purpose: str,
        recipient: str,
    ) -> int:
        """Return how many seconds must pass before a code may be sent; ``0`` for none.

        Asking counts nothing: the send slot and both limits are only read.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
        """
        waits = [await self._wait_of(self._slot_of(realm, user_identifier, purpose))]
        waits.extend(
            [
                await self._wait_of(limiter)
                for limiter in self._limits_of(realm, user_identifier, purpose, recipient)
            ],
        )
        return max(waits)

    def _slot_of(self, realm: str, user_identifier: str, purpose: str) -> LimiterInterface:
        """Return the limiter of the send slot of ``user_identifier``'s codes of ``purpose``."""
        return self._resend_limiter_factory.create(
            self._key_of("user", realm, user_identifier, purpose),
        )

    def _limits_of(
        self,
        realm: str,
        user_identifier: str,
        purpose: str,
        recipient: str,
    ) -> list[LimiterInterface]:
        """Return the limits a code counts under: the user's first, then the address's."""
        limits = [
            self._send_limiter_factory.create(
                self._key_of("user", realm, user_identifier, purpose),
            ),
        ]
        if purpose == EmailAuthCodePurpose.ENROLLMENT:
            limits.append(
                self._recipient_send_limiter_factory.create(
                    self._key_of("recipient", _mailbox_of(recipient)),
                ),
            )
        return limits

    async def _wait_of(self, limiter: LimiterInterface) -> int:
        """Return the seconds until ``limiter`` takes one more, reading it only."""
        peeked = await limiter.consume(0)
        return self._seconds_until(peeked.retry_after.timestamp())

    def _seconds_until(self, instant: float) -> int:
        """Return the whole seconds from now until ``instant``; ``0`` once it passed."""
        return max(0, math.ceil(instant - self._clock.now().timestamp()))

    def _key_of(self, *counted: str) -> str:
        """Return the key ``counted`` counts under: the whole HMAC, so no two counts meet."""
        if self._signing_secret is None:
            self._signing_secret = email_secrets_of(self._secret, self._other_secrets)[0]
        message = (_DOMAIN + json.dumps(list(counted))).encode()
        digest = hmac.new(self._signing_secret.encode(), message, sha256).digest()
        return base64.b64encode(digest).decode("ascii").rstrip("=").translate(_KEY_ALPHABET)


def _mailbox_of(recipient: str) -> str:
    """Return ``recipient`` as a mailbox receives it: lower-cased, a ``+tag`` dropped."""
    local, at, domain = recipient.strip().lower().rpartition("@")
    if not at:
        return domain
    return f"{local.partition('+')[0]}@{domain}"

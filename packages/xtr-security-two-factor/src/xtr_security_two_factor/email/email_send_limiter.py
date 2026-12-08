"""Counting the codes sent by email, and telling how long to wait once too many were."""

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
    from xtr_rate_limiter import RateLimiterFactoryInterface

__all__ = ["EmailSendLimiter"]

_DOMAIN: Final = "two_factor_email_send|v1|"
"""What every counting key starts with, so no other keyed hash made with the secret is one."""

_KEY_ALPHABET: Final = str.maketrans("/+", "._")
"""The base64 alphabet's wire-unsafe pair, replaced with characters a key can carry."""


@final
class EmailSendLimiter:
    """Counts the codes sent by email under two limits, and says how long to wait past them.

    Every code sent for a user is counted under the user's limit, one count
    per realm, user and purpose — so whoever holds a password cannot have the
    step mail without end. An enrolment code is counted under the address's
    limit too, whoever asks — so an enrolment cannot be used to mail a
    stranger. The address is counted as a mailbox receives it: lower-cased,
    and a ``+tag`` of its local part dropped, so spelling it otherwise buys
    no fresh count.

    The counting keys are keyed digests made with the first of the email
    secrets — the same secrets the codes are hashed with, under a domain of
    their own — so the store a count lives in learns no user and no address.
    The secrets are checked the first time a send is counted.
    """

    __slots__ = (
        "_clock",
        "_other_secrets",
        "_recipient_send_limiter_factory",
        "_secret",
        "_send_limiter_factory",
        "_signing_secret",
    )

    def __init__(
        self,
        send_limiter_factory: RateLimiterFactoryInterface,
        recipient_send_limiter_factory: RateLimiterFactoryInterface,
        secret: str | Sequence[str] | None,
        *,
        other_secrets: Mapping[str, Sequence[str]] = NO_OTHER_SECRETS,
        clock: ClockInterface | None = None,
    ) -> None:
        """Count under the two limits, with keys made with ``secret``.

        Args:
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

    async def consume(
        self,
        *,
        realm: str,
        user_identifier: str,
        purpose: str,
        recipient: str,
    ) -> int:
        """Count one code about to be sent, unless a limit refuses it.

        Returns:
            ``0`` when the code is counted and may be sent; otherwise how many
            seconds must pass before one may, a limit having refused it.

        Raises:
            InvalidConfigurationError: When ``email.secret`` is unset, too
                short, or another setting's.
        """
        if purpose == EmailAuthCodePurpose.ENROLLMENT:
            waited = await self._wait_of(
                self._recipient_send_limiter_factory,
                self._key_of("recipient", _mailbox_of(recipient)),
            )
            if waited:
                return waited
        return await self._wait_of(
            self._send_limiter_factory,
            self._key_of("user", realm, user_identifier, purpose),
        )

    async def _wait_of(self, limiter_factory: RateLimiterFactoryInterface, key: str) -> int:
        """Count one send under ``key``; return the seconds to wait when refused, else ``0``."""
        limit = await limiter_factory.create(key).consume()
        if limit.is_accepted():
            return 0
        return max(1, math.ceil(limit.retry_after.timestamp() - self._clock.now().timestamp()))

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

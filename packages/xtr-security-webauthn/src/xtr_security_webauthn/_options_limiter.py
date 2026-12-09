"""The count a firewall's requests for passkey options are kept under, per client."""

from __future__ import annotations

import base64
import hmac
import math
from hashlib import sha256
from typing import TYPE_CHECKING, Final, final

from xtr_clock import SystemClock

from xtr_security_webauthn._client_key import client_key
from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

if TYPE_CHECKING:
    from xtr_clock import ClockInterface
    from xtr_http_message_contracts import ServerRequestInterface
    from xtr_rate_limiter import RateLimiterFactoryInterface

__all__ = ["OptionsLimiter"]

_MIN_SECRET_LENGTH: Final = 32
"""The fewest bytes the secret a client is counted under may have."""


@final
class OptionsLimiter:
    """Counts each client's requests for options on one firewall, and says how long to wait.

    Every request for options stores pending options and, for a username
    typed, looks a user's passkeys up: counting them per client caps what one
    client makes the server keep and look up. The sign-in's options and a
    registration's count in one count. A client is its IPv4 address or its
    IPv6 /64, counted under an HMAC of it, so the storage never holds an
    address.

    The secret is read when the first request is counted, never when the
    limiter is built: the firewall's listeners are built for every request,
    and one left without a secret must not keep the rest of the firewall from
    serving. It has 32 bytes at least, and is none of the decoys' secrets —
    both compared as the environment resolves them, so two variables holding
    one value are caught too.
    """

    __slots__ = ("_clock", "_decoy_secrets", "_firewall_name", "_rate_limiter_factory", "_secret")

    def __init__(
        self,
        rate_limiter_factory: RateLimiterFactoryInterface,
        secret: str | None,
        *,
        firewall_name: str,
        decoy_secrets: str | tuple[str, ...] | None = None,
        clock: ClockInterface | None = None,
    ) -> None:
        """Count under the limit ``rate_limiter_factory`` hands out, keyed with ``secret``.

        Args:
            rate_limiter_factory: Hands out the limiter one client counts under.
            secret: The key the client is counted under an HMAC of.
            firewall_name: The firewall the requests are counted on.
            decoy_secrets: The secrets decoys are made with, or several; the
                counted secret must be none of them. ``None`` for none.
            clock: The reader of the current instant a wait is measured
                against. Defaults to the system clock.
        """
        self._rate_limiter_factory = rate_limiter_factory
        self._secret = secret
        self._firewall_name = firewall_name
        configured = (
            ()
            if not decoy_secrets
            else (decoy_secrets,)
            if isinstance(decoy_secrets, str)
            else decoy_secrets
        )
        self._decoy_secrets: tuple[str, ...] = tuple(configured)
        self._clock: ClockInterface = clock if clock is not None else SystemClock()

    async def consume(self, request: ServerRequestInterface) -> int:
        """Count ``request`` for its client; return how many seconds to wait past the limit.

        Returns:
            ``0`` when the request is counted and may be served; otherwise
            how many seconds must pass before another may be.

        Raises:
            InvalidConfigurationError: When no secret is configured, one is
                under 32 bytes, or it is one of the decoys' secrets.
        """
        limit = await self._rate_limiter_factory.create(self._key_of(request)).consume()
        if limit.is_accepted():
            return 0
        return max(1, math.ceil(limit.retry_after.timestamp() - self._clock.now().timestamp()))

    def _key_of(self, request: ServerRequestInterface) -> str:
        """Return the key ``request``'s client counts under: the whole HMAC of its client.

        Raises:
            InvalidConfigurationError: When no secret is configured: a key
                derived with none would name the address it counts; when one
                is under 32 bytes; or when it is one of the decoys' secrets.
        """
        if not self._secret:
            raise InvalidConfigurationError(
                f'The passkey options of the firewall "{self._firewall_name}" are counted per '
                "client under a secret the application must supply; set "
                '"options_throttling.secret" on its WebauthnAuthenticatorConfig, or set '
                "options_throttling to None."
            )
        if len(self._secret.encode()) < _MIN_SECRET_LENGTH:
            raise InvalidConfigurationError(
                f'The passkey options of the firewall "{self._firewall_name}" are counted under '
                '"options_throttling.secret", which has under 32 bytes; it has 32 bytes at least.'
            )
        if any(self._secret == decoy for decoy in self._decoy_secrets):
            raise InvalidConfigurationError(
                f'The firewall "{self._firewall_name}" counts its options under '
                '"options_throttling.secret", which is one of "fake_credentials_secret": give '
                "each a secret of its own."
            )
        digest = hmac.new(self._secret.encode(), client_key(request).encode(), sha256).digest()
        return base64.urlsafe_b64encode(digest).decode("ascii").rstrip("=")

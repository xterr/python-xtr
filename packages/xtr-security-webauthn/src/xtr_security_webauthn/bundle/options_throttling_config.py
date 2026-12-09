"""How the options endpoints count each client."""

from __future__ import annotations

from dataclasses import dataclass, field

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

__all__ = ["OptionsThrottlingConfig"]


@dataclass(frozen=True, slots=True)
class OptionsThrottlingConfig:
    """The limit each client's requests for options are counted under, per firewall.

    Every request for options stores an item and, for a username-first
    sign-in, looks a user's passkeys up; counting them per client caps what
    one client can make the server keep and look up. A client is its IPv4
    address, or the /64 of its IPv6 one — what one subscriber is handed — and
    is counted under an HMAC of that key, so the storage never holds an
    address. Sixty a minute covers a login page offering conditional sign-in,
    which asks for options on every load, behind a busy shared address.

    Attributes:
        secret: The key the client is counted under an HMAC of: checked when
            the first request is counted, never generated.
        limit: How many requests one client makes per interval.
        interval: The interval, as the rate limiter reads one.

    Raises:
        InvalidConfigurationError: When the limit counts nothing, or the
            interval names nothing.
    """

    secret: str | None = field(default=None, repr=False)
    limit: int = 60
    interval: str = "1 minute"

    def __post_init__(self) -> None:
        """Refuse a limit or an interval no client could be counted under."""
        if self.limit < 1:
            raise InvalidConfigurationError(
                f'The setting "options_throttling.limit" is {self.limit}; a client makes one '
                "request at least."
            )
        if self.interval == "":
            raise InvalidConfigurationError(
                'The setting "options_throttling.interval" names no interval, as "1 minute" does.'
            )

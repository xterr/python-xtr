"""Where a ceremony's pending options wait: the session, or a cache pool."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

__all__ = ["CacheOptionsStorageConfig", "SessionOptionsStorageConfig"]


@dataclass(frozen=True, slots=True)
class SessionOptionsStorageConfig:
    """Keep pending options in the firewall's session: nothing to run beside the application.

    One taking is not atomic across two requests of one session: a ceremony
    stays single use by its binding instead (the record's use count, the
    unique credential id). A stateless firewall keeps no session, and is
    refused with it.

    Attributes:
        type: The discriminator, always ``"session"``.
    """

    type: Literal["session"] = "session"


@dataclass(frozen=True, slots=True)
class CacheOptionsStorageConfig:
    """Keep pending options in the application's cache pool, claimed under a lock.

    The one storage that takes atomically: for a stateless firewall, or
    several workers sharing the pool. Needs the cache bundle.

    Attributes:
        lock_ttl: How many seconds a claim holds when its taker never lets
            go of it.
        type: The discriminator, always ``"cache"``.

    Raises:
        InvalidConfigurationError: When a claim would hold no time at all.
    """

    lock_ttl: float = 30.0
    type: Literal["cache"] = "cache"

    def __post_init__(self) -> None:
        """Refuse a claim that would never hold."""
        if self.lock_ttl <= 0:
            raise InvalidConfigurationError(
                f'The setting "options_storage.lock_ttl" is {self.lock_ttl}; a claim holds a few '
                "seconds at least."
            )

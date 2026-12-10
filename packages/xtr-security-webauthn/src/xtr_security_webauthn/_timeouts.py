"""How long a ceremony gives the browser, and so how long its options wait."""

from __future__ import annotations

from typing import Final

__all__ = ["DEFAULT_TIMEOUT", "MAX_TIMEOUT", "MIN_TIMEOUT", "is_allowed_timeout"]

DEFAULT_TIMEOUT: Final = 300_000
"""Five minutes, in milliseconds: the low end of the range WebAuthn recommends.

Long enough for a user-verification gesture, and the shortest pending options
live — which bounds a restored-session replay, a session's growth and a decoy's
standing.
"""

MIN_TIMEOUT: Final = 30_000
"""Half a minute, in milliseconds: shorter fails users still reaching for their device."""

MAX_TIMEOUT: Final = 600_000
"""Ten minutes, in milliseconds: the high end of the range WebAuthn recommends."""


def is_allowed_timeout(timeout: int) -> bool:
    """Tell whether ``timeout`` milliseconds lie within the range a ceremony may give."""
    return MIN_TIMEOUT <= timeout <= MAX_TIMEOUT

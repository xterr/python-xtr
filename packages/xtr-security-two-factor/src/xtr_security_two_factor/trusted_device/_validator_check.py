"""Telling a validator a browser presents: the current one, the one it replaced, or a copy.

A trusted browser's validator changes each time the browser is honoured, and
the server keeps a keyed hash of the current validator and of the one it
replaced. The current one honours the browser; the one replaced honours it
within :data:`GRACE` — a second tab of the same browser racing the first —
and any other is a copied cookie.
"""

from __future__ import annotations

import hmac
from datetime import timedelta
from typing import TYPE_CHECKING, Final

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = ["GRACE", "matches", "within_grace"]

GRACE: Final = timedelta(seconds=60)
"""How long after a validator changed the one it replaced still honours the browser.

Two tabs signing in at once present the same cookie; the one losing the
change of its validator is the same browser, not a thief.
"""


def matches(stored: str | None, hashes: Sequence[str]) -> bool:
    """Tell whether ``stored`` is one of ``hashes``, comparing each in constant time.

    Every hash is compared, a match or not, so how long the check takes tells
    nothing of which secret — the newest or an older one — produced it.
    """
    if stored is None:
        return False
    found = False
    for candidate in hashes:
        found = hmac.compare_digest(stored, candidate) or found
    return found


def within_grace(device: TrustedDeviceInterface, now: datetime) -> bool:
    """Tell whether ``device``'s validator changed no longer than :data:`GRACE` before ``now``."""
    last_used_at = device.get_last_used_at()
    return last_used_at is not None and now - last_used_at <= GRACE

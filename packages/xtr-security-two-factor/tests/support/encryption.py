"""Keys a test encrypts second factors' secrets under, written as an application writes them."""

from __future__ import annotations

import base64
from typing import Final

__all__ = ["KEY", "OTHER_KEY"]


def _base64url(raw: bytes) -> str:
    """Return ``raw`` as unpadded base64url, the way a key is supplied."""
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


KEY: Final = _base64url(bytes(range(32)))
"""A key of 32 bytes, as base64url — the one a test encrypts with."""

OTHER_KEY: Final = _base64url(bytes(range(32, 64)))
"""Another key of 32 bytes — the one a test rotates away from, or to."""

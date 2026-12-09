"""Whether an authenticator is part of the device or carried apart from it."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["AuthenticatorAttachment"]


@unique
class AuthenticatorAttachment(StrEnum):
    """Whether an authenticator is built into the browser's device, or reached apart from it."""

    PLATFORM = "platform"
    """Built into the device: a laptop's fingerprint reader, a phone's screen lock."""

    CROSS_PLATFORM = "cross-platform"
    """Reached apart from the device: a security key, a phone scanned over hybrid."""

"""Which kind of authenticator the browser should offer first."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["PublicKeyCredentialHint"]


@unique
class PublicKeyCredentialHint(StrEnum):
    """Which kind of authenticator a ceremony suggests the browser offer first.

    A hint orders what the browser shows; it limits nothing, and a browser that
    does not know one ignores it.
    """

    SECURITY_KEY = "security-key"
    """A security key the user carries."""

    CLIENT_DEVICE = "client-device"
    """The device the browser runs on."""

    HYBRID = "hybrid"
    """Another device, typically a phone."""

"""How a browser reaches an authenticator."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["AuthenticatorTransport"]


@unique
class AuthenticatorTransport(StrEnum):
    """How a browser reaches an authenticator, kept so it is offered the same way next time."""

    USB = "usb"
    """Plugged in over USB."""

    NFC = "nfc"
    """Touched to the device over NFC."""

    BLE = "ble"
    """Over Bluetooth Low Energy."""

    SMART_CARD = "smart-card"
    """Through a smart card reader."""

    HYBRID = "hybrid"
    """On another device — a phone — found over a scanned code and Bluetooth."""

    INTERNAL = "internal"
    """Part of the device itself."""

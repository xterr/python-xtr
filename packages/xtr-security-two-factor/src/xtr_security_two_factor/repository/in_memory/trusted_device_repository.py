"""Trusted browsers kept in this process, each validator changed by exactly one caller."""

from __future__ import annotations

from typing import TYPE_CHECKING, final, override

from xtr_clock import SystemClock

from xtr_security_two_factor.repository.trusted_device_repository_interface import (
    TrustedDeviceRepositoryInterface,
)

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_clock import ClockInterface

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = ["TrustedDeviceRepository"]


@final
class TrustedDeviceRepository(TrustedDeviceRepositoryInterface):
    """Holds the trusted browsers in a mapping, for one process.

    For tests and single-process demonstrations. :meth:`rotate` decides and
    writes without awaiting anything in between, so within this process
    exactly one of two requests presenting the same cookie changes its
    validator. Across processes it gives nothing, because there is nothing
    shared to race over.

    The comparison :meth:`rotate` makes is of the hash the caller read with the
    hash held, not of anything a browser sent: whether the cookie's validator
    matches is the caller's to tell, in constant time, before it rotates.
    """

    __slots__ = ("_clock", "_devices")

    def __init__(self, clock: ClockInterface | None = None) -> None:
        """Read the end of a trust against ``clock``, the system clock when left out."""
        self._clock: ClockInterface = clock if clock is not None else SystemClock()
        self._devices: dict[str, TrustedDeviceInterface] = {}

    @override
    def __repr__(self) -> str:
        """Name the type and how many browsers are held, never whose."""
        return f"{type(self).__name__}(held={len(self._devices)})"

    @override
    async def find(self, identifier: str) -> TrustedDeviceInterface | None:
        """Return the browser stored as ``identifier``, or ``None``."""
        return self._devices.get(identifier)

    @override
    async def save(self, device: TrustedDeviceInterface) -> None:
        """Store ``device``, new or already known."""
        self._devices[device.get_identifier()] = device

    @override
    async def remove(self, device: TrustedDeviceInterface) -> None:
        """Forget ``device``; forgetting one that is not stored is no error."""
        _ = self._devices.pop(device.get_identifier(), None)

    @override
    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every browser ``user_identifier`` trusted in ``realm``."""
        self._devices = {
            identifier: device
            for identifier, device in self._devices.items()
            if not _belongs_to(device, realm, user_identifier)
        }

    @override
    async def rotate(
        self,
        device: TrustedDeviceInterface,
        expected_token_hash: str,
        token_hash: str,
        last_used_at: datetime,
    ) -> bool:
        """Change the validator's hash if it is still the one expected, and say whether this did."""
        stored = self._devices.get(device.get_identifier())
        if stored is None or stored.get_token_hash() != expected_token_hash:
            return False
        _ = stored.rotate(token_hash, last_used_at)
        if device is not stored:
            _ = device.rotate(token_hash, last_used_at)

        return True

    @override
    async def clear_expired(self) -> int:
        """Forget every browser whose trust has ended, and return how many went."""
        now = self._clock.now()
        kept = {
            identifier: device
            for identifier, device in self._devices.items()
            if not device.is_expired(now)
        }
        cleared = len(self._devices) - len(kept)
        self._devices = kept

        return cleared

    @override
    async def list(self, realm: str, user_identifier: str) -> Sequence[TrustedDeviceInterface]:
        """Return every browser ``user_identifier`` trusted in ``realm``, in the order trusted."""
        return tuple(
            device
            for device in self._devices.values()
            if _belongs_to(device, realm, user_identifier)
        )


def _belongs_to(device: TrustedDeviceInterface, realm: str, user_identifier: str) -> bool:
    """Tell whether ``device`` was trusted by ``user_identifier`` in ``realm``."""
    return device.get_realm() == realm and device.get_user_identifier() == user_identifier

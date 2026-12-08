"""Where trusted browsers are read, listed, written, rotated and swept."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

    from xtr_security_two_factor.model.trusted_device_interface import TrustedDeviceInterface

__all__ = ["TrustedDeviceRepositoryInterface"]


@runtime_checkable
class TrustedDeviceRepositoryInterface(Protocol):
    """Reads and writes the browsers users trusted, changes a validator once, sweeps the ended.

    A browser is found by the identifier its cookie carries, and listed with
    every other browser its user trusted in a realm, so a user can be shown
    them and forget one or all.

    :meth:`rotate` decides and writes in one step: two requests presenting the
    same cookie at once must not both change its validator, or each would hand
    the browser a cookie the other one made worthless. An implementation must
    rotate conditionally — one statement that changes the validator only where
    it is still the one expected, and reports whether it changed anything —
    rather than reading the browser, checking it and saving it back.
    """

    async def find(self, identifier: str) -> TrustedDeviceInterface | None:
        """Return the browser stored as ``identifier``, or ``None``."""
        ...

    async def save(self, device: TrustedDeviceInterface) -> None:
        """Store ``device``, new or already known."""
        ...

    async def remove(self, device: TrustedDeviceInterface) -> None:
        """Forget ``device``; forgetting one that is not stored is no error."""
        ...

    async def remove_all(self, realm: str, user_identifier: str) -> None:
        """Forget every browser ``user_identifier`` trusted in ``realm``."""
        ...

    async def rotate(
        self,
        device: TrustedDeviceInterface,
        expected_token_hash: str,
        token_hash: str,
        last_used_at: datetime,
    ) -> bool:
        """Change the validator's hash from ``expected_token_hash`` to ``token_hash``, in one step.

        The hash replaced is kept as the previous one, and ``last_used_at``
        recorded. When this call wins, the browser handed in records it too.

        Returns:
            Whether this call is what changed it: ``True`` when the stored
            hash was still ``expected_token_hash``, ``False`` when another
            change came first or the browser is not stored.
        """
        ...

    async def clear_expired(self) -> int:
        """Forget every browser whose trust has ended, and return how many went.

        A trust ending at this very instant still holds, and is kept.
        """
        ...

    async def list(self, realm: str, user_identifier: str) -> Sequence[TrustedDeviceInterface]:
        """Return every browser ``user_identifier`` trusted in ``realm``, ended or not."""
        ...

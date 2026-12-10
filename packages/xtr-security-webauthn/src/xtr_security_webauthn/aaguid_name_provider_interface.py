"""What names the authenticator model an AAGUID stands for."""

from __future__ import annotations

from typing import TYPE_CHECKING, Protocol, runtime_checkable

if TYPE_CHECKING:
    from uuid import UUID

__all__ = ["AaguidNameProviderInterface"]


@runtime_checkable
class AaguidNameProviderInterface(Protocol):
    """Names the authenticator model — a password manager, a security key — behind an AAGUID.

    The passkey list shows a provider's name only through one of these: the
    package ships no list of models, so without one an application shows none.
    """

    async def name_of(self, aaguid: UUID) -> str | None:
        """Return the name of the model ``aaguid`` stands for, or ``None`` when unknown."""
        ...

"""What remembers which providers of a pending sign-in were prepared."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["PreparationRecorderInterface"]


@runtime_checkable
class PreparationRecorderInterface(Protocol):
    """Remembers which providers of a pending sign-in were prepared.

    Preparing a provider sends something — an email, a challenge — so it
    happens once per pending sign-in, not on every request showing its form:
    the recorder says whether it already happened, and records it when it
    has.
    """

    def is_two_factor_provider_prepared(self, firewall_name: str, provider_name: str) -> bool:
        """Tell whether the pending sign-in on ``firewall_name`` prepared ``provider_name``."""
        ...

    def set_two_factor_provider_prepared(self, firewall_name: str, provider_name: str) -> None:
        """Record that the pending sign-in on ``firewall_name`` prepared ``provider_name``."""
        ...

"""What an error raised while talking to a translation provider answers to."""

from __future__ import annotations

from typing import Protocol, runtime_checkable

__all__ = ["ProviderErrorInterface"]


@runtime_checkable
class ProviderErrorInterface(Protocol):
    """An error that carries what was exchanged with a provider, for whoever investigates it."""

    @property
    def debug(self) -> str:
        """The trace of the exchange that failed, or ``""`` when none was recorded."""
        ...

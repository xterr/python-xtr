"""A translation provider the push and pull commands exchange translations with."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["ProviderConfig"]


@final
@dataclass(frozen=True, slots=True)
class ProviderConfig:
    """Where a provider is reached, and what it holds.

    Attributes:
        dsn: The provider's address, its scheme naming the kind of provider —
            ``null://null`` for one that holds nothing. Keep credentials in an
            environment variable: ``"%env(TRANSLATION_DSN)%"``.
        domains: The domains it holds; the commands then exchange those alone.
        locales: The locales it holds; the request locale's enabled locales when empty.
    """

    dsn: str
    domains: tuple[str, ...] = ()
    locales: tuple[str, ...] = ()

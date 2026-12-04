"""The configuration of one provider, as the provider collection is built from it."""

from __future__ import annotations

from typing import TYPE_CHECKING, NotRequired, TypedDict

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = ["TranslationProviderConfig"]


class TranslationProviderConfig(TypedDict):
    """One provider's configuration.

    Attributes:
        dsn: Where the provider is reached, and how; see :class:`Dsn`.
        locales: The locales it holds; absent or empty for every enabled locale.
        domains: The domains it holds; absent or empty for any.
    """

    dsn: str
    locales: NotRequired[Sequence[str]]
    domains: NotRequired[Sequence[str]]

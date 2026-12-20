"""One question a profiled request asked the asset packages, as the panel shows it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, final

__all__ = ["AssetLookup"]


@final
@dataclass(frozen=True, slots=True)
class AssetLookup:
    """A path the request resolved through the asset packages, and what it resolved to.

    Attributes:
        method: What was asked: ``url`` for the versioned URL, ``version`` for the version
            alone, ``base_url`` for the URL never versioned — the one an entry's tags load.
        path: The path asked for, as the template or the code gave it.
        package: The name of the package it resolved through: the one asked for, or the
            default one's; ``None`` for a default package registered under no name.
        answer: The URL, or the version, it resolved to.
    """

    method: Literal["url", "version", "base_url"]
    path: str
    package: str | None
    answer: str

    def to_data(self) -> dict[str, object]:
        """Return the lookup as the JSON-safe mapping a profile keeps."""
        return {
            "method": self.method,
            "path": self.path,
            "package": self.package,
            "answer": self.answer,
        }

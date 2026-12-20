"""The tags one entry point wrote into a profiled response, as the panel shows them."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, final

__all__ = ["RenderedEntry"]


@final
@dataclass(frozen=True, slots=True)
class RenderedEntry:
    """What a page asked to load an entry point with, and the tags it got.

    Attributes:
        kind: Which tags were asked for: ``script`` for the module and its preloads, ``link``
            for the stylesheets.
        entry: The entry point, as the manifest names it: ``src/main.ts``.
        package: The package named for it; ``None`` for the default one.
        tags: Each tag written, in order; none when the response had them all already.
        dev_server: The origin of the dev server the tags load from; ``None`` when they load
            the build.
    """

    kind: Literal["script", "link"]
    entry: str
    package: str | None
    tags: tuple[str, ...]
    dev_server: str | None

    def to_data(self) -> dict[str, object]:
        """Return the entry as the JSON-safe mapping a profile keeps."""
        return {
            "kind": self.kind,
            "entry": self.entry,
            "package": self.package,
            "tags": list(self.tags),
            "dev_server": self.dev_server,
        }

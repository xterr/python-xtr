"""What a build wrote for one name a template knows."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

__all__ = ["ManifestEntry"]


@final
@dataclass(frozen=True, slots=True)
class ManifestEntry:
    """What a build wrote for one name a template knows.

    Paths are as the manifest writes them, relative to the build's output
    directory; a package turns them into URLs. A manifest that only maps
    names to files fills :attr:`file` and leaves the rest empty.

    Attributes:
        file: The file the build wrote, its name carrying its content hash.
        css: The stylesheets the chunk imports, to be linked before it runs.
        imports: The manifest keys of the chunks it imports statically —
            keys, not files, so a caller follows them through the manifest.
        dynamic_imports: The manifest keys of the chunks it may load later.
        assets: The other files it imports: images, fonts.
        is_entry: Whether a page loads it directly, rather than only through
            another chunk.
        integrity: Its subresource integrity hash, when the build wrote one.
        src: The source file it was built from, when known.
    """

    file: str
    css: tuple[str, ...] = ()
    imports: tuple[str, ...] = ()
    dynamic_imports: tuple[str, ...] = ()
    assets: tuple[str, ...] = ()
    is_entry: bool = False
    integrity: str | None = None
    src: str | None = None

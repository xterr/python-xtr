"""The tags loading an entry point of a Vite build, and the dev server serving it meanwhile.

A page loads a Vite build through its entry points — ``src/main.ts`` — and
each needs several tags: its stylesheets, its module, and a preload for every
chunk it imports. :class:`EntryTagRenderer` reads them off the manifest, or,
while developing, points them at the :class:`DevServer`.
"""

from __future__ import annotations

from .dev_server import DevServer
from .entry_tag_renderer import EntryTagRenderer
from .rendered_tags import RenderedTags
from .tag import Tag, TagKind

__all__ = ["DevServer", "EntryTagRenderer", "RenderedTags", "Tag", "TagKind"]

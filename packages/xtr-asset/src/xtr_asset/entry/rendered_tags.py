"""The URLs one response already loads, so a second entry does not load them again."""

from __future__ import annotations

from typing import final

__all__ = ["RenderedTags"]


@final
class RenderedTags:
    """The URLs the response being rendered already has a tag for.

    Two entries of one page often share a chunk or a stylesheet, and a page
    rendering both — or one entry twice, from a layout and a partial — must
    load it once. The tags of each entry skip the URLs here and add theirs.

    One belongs to one response: the container builds one per unit of work,
    a request being served. Shared between responses, a page would miss the
    tags another page rendered first.

    It is changed in place, because recording what was rendered is its
    whole purpose.
    """

    __slots__ = ("_urls",)

    def __init__(self) -> None:
        """Start with nothing rendered."""
        self._urls: set[str] = set()

    def __contains__(self, url: str) -> bool:
        """Return whether a tag for ``url`` is rendered already."""
        return url in self._urls

    def add(self, url: str) -> None:
        """Record that a tag for ``url`` is rendered."""
        self._urls.add(url)

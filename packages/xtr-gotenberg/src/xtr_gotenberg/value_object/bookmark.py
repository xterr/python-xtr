"""An item of a PDF's outline, with the items nested under it."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from .json_value import JsonValue

__all__ = ["Bookmark"]


@final
@dataclass(frozen=True, slots=True)
class Bookmark:
    """An item of a PDF's outline — the bookmarks a reader lists beside the pages.

    Each leads to a page and may hold items of its own, so a whole outline is a tuple of these.
    """

    title: str
    page_number: int
    """The page it leads to, counted from 1."""

    children: tuple[Bookmark, ...] = ()

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a blank title, or a page before the first."""
        if not self.title.strip():
            raise InvalidBuilderConfigurationError("A bookmark needs a title")
        if self.page_number < 1:
            raise InvalidBuilderConfigurationError(
                f"Bookmark '{self.title}' must lead to a page of 1 or more, got {self.page_number}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of the ``bookmarks`` form field for this bookmark and its children."""
        return {
            "title": self.title,
            "pageNumber": self.page_number,
            "children": [child.to_json() for child in self.children],
        }

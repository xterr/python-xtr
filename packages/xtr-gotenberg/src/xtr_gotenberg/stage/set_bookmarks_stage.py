"""The stage replacing the outline of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.value_object import Bookmark

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["SetBookmarksStage"]


@final
@dataclass(frozen=True, slots=True)
class SetBookmarksStage:
    """Replace the outline of each PDF — the bookmarks a reader lists beside the pages."""

    operation: ClassVar[StageOperation] = StageOperation.SET_BOOKMARKS

    bookmarks: tuple[Bookmark, ...]
    """The new outline's top items, each holding its own."""

    def __post_init__(self) -> None:
        """Refuse an empty outline, which Gotenberg answers with a 400.

        Raises:
            MissingRequiredFieldError: When ``bookmarks`` is empty.
        """
        if not self.bookmarks:
            raise MissingRequiredFieldError(
                "The set-bookmarks stage needs at least one bookmark, such as Bookmark('Intro', 1)"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` writing the outline."""
        return stage_json(
            self.operation, {"bookmarks": [bookmark.to_json() for bookmark in self.bookmarks]}
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the outline travels in the stage itself."""
        return ()

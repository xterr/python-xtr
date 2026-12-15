"""The builder replacing the outline of each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.stage import SetBookmarksStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import Bookmark

__all__ = ["SetBookmarksPdfBuilder"]


@final
class SetBookmarksPdfBuilder(StageOptionsBuilder, stage=SetBookmarksStage):
    """Replaces the outline of each PDF — the bookmarks a reader lists beside the pages.

    Sends to ``forms/pdf/set-bookmarks``, the options of
    :class:`~xtr_gotenberg.stage.SetBookmarksStage`.
    """

    def bookmarks(self, *bookmarks: Bookmark) -> Self:
        """Give the new outline, in place of any bookmarks given before.

        Args:
            *bookmarks: The outline's top items, each holding its own. None at all unsets
                them.

        Returns:
            This builder.
        """
        return self._set_stage_option("bookmarks", bookmarks or None)

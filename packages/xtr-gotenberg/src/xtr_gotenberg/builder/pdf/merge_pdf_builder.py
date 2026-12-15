"""The builder merging PDFs into one."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import MergeStage
from xtr_gotenberg.value_object import FileBookmarks

from ._stage_options import StageOptionsBuilder

__all__ = ["MergePdfBuilder"]


@final
class MergePdfBuilder(StageOptionsBuilder, stage=MergeStage):
    """Merges the PDFs into one, in the order of their names, or of the calls giving them.

    Sends to ``forms/pdf/merge``, the options of :class:`~xtr_gotenberg.stage.MergeStage`.
    """

    @configuration_node
    def file_bookmarks(self, bookmarks: FileBookmarks) -> Self:
        """Add a bookmark leading to each PDF's first page, its own outline nested under it.

        Args:
            bookmarks: How each PDF's bookmark is labelled.

        Returns:
            This builder.
        """
        return self._set_stage_option("file_bookmarks", bookmarks)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be merged: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

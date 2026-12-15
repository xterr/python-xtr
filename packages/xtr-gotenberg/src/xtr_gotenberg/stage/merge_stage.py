"""The stage merging the PDFs into one."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.value_object import FileBookmarks

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["MergeStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class MergeStage:
    """Merge the PDFs into one, in the order Gotenberg sorts their file names in."""

    operation: ClassVar[StageOperation] = StageOperation.MERGE

    file_bookmarks: FileBookmarks | None = None
    """Adds a bookmark leading to each PDF's first page, its own outline nested under it."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be merged: no signature survives a new file, so each is dropped."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` merging the PDFs."""
        bookmarks = None if self.file_bookmarks is None else self.file_bookmarks.to_json()
        return stage_json(
            self.operation, {"fileBookmarks": bookmarks, "dropSignatures": self.drop_signatures}
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: a merge reads only the PDFs it merges."""
        return ()

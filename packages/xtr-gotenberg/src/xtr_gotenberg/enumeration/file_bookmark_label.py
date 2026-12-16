"""Where the bookmark a merge adds for each PDF takes its label from."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["FileBookmarkLabel"]


@unique
class FileBookmarkLabel(StrEnum):
    """Where the bookmark a merge adds for each PDF takes its label from.

    Sources are tried in the order given, and the first that is not blank labels it; the
    filename always comes last, so every PDF gets a label.
    """

    TITLE = "title"
    """The PDF's title metadata."""

    FILENAME = "filename"
    """The PDF's filename, without its extension."""

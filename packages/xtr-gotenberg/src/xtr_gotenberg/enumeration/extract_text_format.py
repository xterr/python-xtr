"""The formats the text of a PDF is extracted in."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["ExtractTextFormat"]


@unique
class ExtractTextFormat(StrEnum):
    """The format the text of a PDF is extracted in."""

    TEXT = "text"
    """Plain text, in a ``.txt`` file."""

    MARKDOWN = "markdown"
    """A ``.md`` file with the headings, lists, tables and links the PDF's structure gives."""

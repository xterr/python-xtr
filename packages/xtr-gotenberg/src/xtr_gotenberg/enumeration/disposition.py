"""Whether a browser shows a generated file or saves it."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["Disposition"]


@unique
class Disposition(StrEnum):
    """Whether a browser shows a generated file or saves it.

    The type of the ``Content-Disposition`` header a result answers an HTTP request with.
    """

    INLINE = "inline"
    """Shown in the browser, as a PDF viewer or an image would be."""

    ATTACHMENT = "attachment"
    """Saved as a download, under the file's name."""

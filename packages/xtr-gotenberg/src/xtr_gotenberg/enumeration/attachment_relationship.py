"""How a file attached to a PDF relates to the document."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["AttachmentRelationship"]


@unique
class AttachmentRelationship(StrEnum):
    """How a file attached to a PDF relates to the document.

    Giving one makes the file a PDF/A-3 associated file — the data an electronic invoice
    carries, the source a document was made from.
    """

    SOURCE = "Source"
    DATA = "Data"
    ALTERNATIVE = "Alternative"
    SUPPLEMENT = "Supplement"
    UNSPECIFIED = "Unspecified"

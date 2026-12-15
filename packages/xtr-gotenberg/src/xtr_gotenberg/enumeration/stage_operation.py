"""The operations a PDF goes through, as stages of one request or on a route of their own."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["StageOperation"]


@unique
class StageOperation(StrEnum):
    """An operation a PDF goes through.

    Each value is both the ``op`` key of an item of ``stages`` and the last segment of the
    ``/forms/pdf/...`` route running that operation alone.
    """

    MERGE = "merge"
    SPLIT = "split"
    SELECT = "select"
    DELETE = "delete"
    INSERT = "insert"
    ROTATE = "rotate"
    STAMP_TEXT = "stamp-text"
    STAMP_IMAGE = "stamp-image"
    STAMP_PDF = "stamp-pdf"
    COMPOSE = "compose"
    SET_METADATA = "set-metadata"
    CLEAR_METADATA = "clear-metadata"
    SET_BOOKMARKS = "set-bookmarks"
    SET_FORM = "set-form"
    FLATTEN_FORM = "flatten-form"
    FLATTEN_TRANSPARENCY = "flatten-transparency"
    CONVERT_COLORS = "convert-colors"
    REDACT = "redact"
    AUTOTAG = "autotag"
    ATTACH = "attach"
    DETACH = "detach"
    OPTIMIZE = "optimize"
    ENCRYPT = "encrypt"
    DECRYPT = "decrypt"
    REMEDIATE = "remediate"
    SIGN = "sign"
    TIMESTAMP = "timestamp"
    RENDER = "render"
    EXTRACT_ATTACHMENTS = "extract-attachments"
    EXTRACT_TEXT = "extract-text"

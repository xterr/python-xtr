"""What a reader of an encrypted PDF may do without the owner password."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["EncryptionPermission"]


@unique
class EncryptionPermission(StrEnum):
    """Something a reader of an encrypted PDF may do without the owner password.

    Each is a key of the ``permissions`` Gotenberg takes, in the order it declares them; see
    :class:`~xtr_gotenberg.value_object.EncryptionPermissions`.
    """

    PRINT = "print"
    PRINT_HIGH_QUALITY = "printHighQuality"
    MODIFY_CONTENT = "modifyContent"
    EXTRACT_TEXT = "extractText"
    MODIFY_ANNOTATIONS = "modifyAnnotations"
    FILL_FORMS = "fillForms"
    ASSEMBLE = "assemble"

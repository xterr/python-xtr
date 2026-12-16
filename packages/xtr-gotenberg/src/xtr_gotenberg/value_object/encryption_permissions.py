"""What a reader of an encrypted PDF may do without the owner password."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_gotenberg.enumeration import EncryptionPermission

if TYPE_CHECKING:
    from .json_value import JsonValue

__all__ = ["EncryptionPermissions"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EncryptionPermissions:
    """What a reader of an encrypted PDF may do without the owner password.

    Everything is allowed unless denied, as Gotenberg has it, so a permission is turned off by
    naming it: ``EncryptionPermissions(print=False)``.
    """

    print: bool = True
    print_high_quality: bool = True
    modify_content: bool = True
    extract_text: bool = True
    modify_annotations: bool = True
    fill_forms: bool = True
    assemble: bool = True

    def to_json(self) -> dict[str, JsonValue]:
        """Return the ``permissions`` form field, every permission named and set."""
        return {
            EncryptionPermission.PRINT.value: self.print,
            EncryptionPermission.PRINT_HIGH_QUALITY.value: self.print_high_quality,
            EncryptionPermission.MODIFY_CONTENT.value: self.modify_content,
            EncryptionPermission.EXTRACT_TEXT.value: self.extract_text,
            EncryptionPermission.MODIFY_ANNOTATIONS.value: self.modify_annotations,
            EncryptionPermission.FILL_FORMS.value: self.fill_forms,
            EncryptionPermission.ASSEMBLE.value: self.assemble,
        }

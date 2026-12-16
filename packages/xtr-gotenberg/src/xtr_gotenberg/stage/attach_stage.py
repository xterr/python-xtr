"""The stage embedding a file in each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import AttachmentRelationship, StageOperation

from ._file_reference import file_reference
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import JsonValue

__all__ = ["AttachStage"]


@final
@dataclass(frozen=True, slots=True)
class AttachStage:
    """Embed an uploaded file in each PDF — the data of an invoice, the source of a report."""

    operation: ClassVar[StageOperation] = StageOperation.ATTACH

    file: MultipartFile
    """The file to embed, uploaded with the stage."""

    _: KW_ONLY

    name: str | None = None
    """The name the PDF lists the file under; the upload's name when left out."""

    mime_type: str | None = None
    relationship: AttachmentRelationship | None = None
    """Makes the file a PDF/A-3 associated file, related to the document this way."""

    def __post_init__(self) -> None:
        """Refuse a file Gotenberg cannot find.

        Raises:
            InvalidBuilderConfigurationError: When ``file`` has no name left once sanitized.
        """
        _ = file_reference(self.file)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` embedding the file, naming it as uploaded."""
        return stage_json(
            self.operation,
            {
                "file": file_reference(self.file),
                "name": self.name,
                "mimeType": self.mime_type,
                "relationship": self.relationship,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return the file, which the request uploads for the stage to find."""
        return (self.file,)

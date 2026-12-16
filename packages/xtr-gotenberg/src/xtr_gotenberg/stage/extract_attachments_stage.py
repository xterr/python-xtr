"""The stage writing out the files embedded in each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["ExtractAttachmentsStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ExtractAttachmentsStage:
    """Write out the files embedded in each PDF, added to what the request answers with.

    Gotenberg runs it only among the last stages, once the PDFs are final. A single file comes
    back as it is, with its own content type; several outputs, in a ZIP archive.
    """

    operation: ClassVar[StageOperation] = StageOperation.EXTRACT_ATTACHMENTS

    name: str | None = None
    """The one embedded file to write out; every one when left out."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` writing out the files."""
        return stage_json(self.operation, {"name": self.name})

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the stage names a file inside the PDFs, not an upload."""
        return ()

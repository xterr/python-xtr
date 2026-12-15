"""The stage writing out the text of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import ExtractTextFormat, StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["ExtractTextStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ExtractTextStage:
    """Write out the text each PDF shows, added to what the request answers with.

    Gotenberg runs it only among the last stages, once the PDFs are final. A single text file
    comes back as it is; several outputs, in a ZIP archive.
    """

    operation: ClassVar[StageOperation] = StageOperation.EXTRACT_TEXT

    pages: str | None = None
    """The pages to read, such as ``"1-2"``; every page when left out."""

    format: ExtractTextFormat | None = None
    """Plain text when left out."""

    invisible: bool | None = None
    """Adds the text a searchable scan carries under its image."""

    artifacts: bool | None = None
    """Adds the headers, footers and page numbers."""

    annotations: bool | None = None
    """Adds the text annotations show."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` writing out the text."""
        return stage_json(
            self.operation,
            {
                "pages": self.pages,
                "format": self.format,
                "invisible": self.invisible,
                "artifacts": self.artifacts,
                "annotations": self.annotations,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: extraction reads only the PDFs it reads the text of."""
        return ()

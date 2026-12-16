"""The stage clearing the metadata of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["ClearMetadataStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ClearMetadataStage:
    """Remove the metadata of each PDF: every document information entry and its XMP packet."""

    operation: ClassVar[StageOperation] = StageOperation.CLEAR_METADATA

    drop_signatures: bool | None = None
    """Lets a signed PDF be cleared: no signature survives a new file, so each is dropped."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` clearing the metadata."""
        return stage_json(self.operation, {"dropSignatures": self.drop_signatures})

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: clearing reads only the PDFs it clears."""
        return ()

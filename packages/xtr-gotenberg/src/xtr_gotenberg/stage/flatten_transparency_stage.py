"""The stage replacing the transparent content of each PDF with opaque content."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["FlattenTransparencyStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class FlattenTransparencyStage:
    """Replace the transparent content of each PDF with opaque content that looks the same.

    What a print workflow, or a conformance profile, that knows no transparency needs.
    """

    operation: ClassVar[StageOperation] = StageOperation.FLATTEN_TRANSPARENCY

    drop_signatures: bool | None = None
    """Lets a signed PDF be flattened: no signature survives a new file, so each is dropped."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` flattening the transparency."""
        return stage_json(self.operation, {"dropSignatures": self.drop_signatures})

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: flattening reads only the PDFs it flattens."""
        return ()

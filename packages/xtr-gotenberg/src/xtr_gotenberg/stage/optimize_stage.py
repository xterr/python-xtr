"""The stage shrinking each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["OptimizeStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class OptimizeStage:
    """Shrink each PDF. Every step runs unless turned off with ``False``."""

    operation: ClassVar[StageOperation] = StageOperation.OPTIMIZE

    object_streams: bool | None = None
    """Packs the PDF's objects into compressed streams."""

    dedup: bool | None = None
    """Keeps one copy of objects found more than once."""

    recompress_images: bool | None = None
    compress_streams: bool | None = None
    subset_fonts: bool | None = None
    """Keeps only the glyphs the PDF uses of each embedded font."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be optimized: no signature survives a new file, so each is dropped."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` shrinking the PDFs."""
        return stage_json(
            self.operation,
            {
                "objectStreams": self.object_streams,
                "dedup": self.dedup,
                "recompressImages": self.recompress_images,
                "compressStreams": self.compress_streams,
                "subsetFonts": self.subset_fonts,
                "dropSignatures": self.drop_signatures,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: optimizing reads only the PDFs it shrinks."""
        return ()

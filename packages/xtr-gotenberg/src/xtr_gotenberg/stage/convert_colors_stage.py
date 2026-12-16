"""The stage converting the colors of each PDF to one color space."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import ColorTarget, StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["ConvertColorsStage"]


@final
@dataclass(frozen=True, slots=True)
class ConvertColorsStage:
    """Convert every color of each PDF to one color space, as a printer or an archive wants."""

    operation: ClassVar[StageOperation] = StageOperation.CONVERT_COLORS

    target: ColorTarget

    _: KW_ONLY

    drop_signatures: bool | None = None
    """Lets a signed PDF be converted: no signature survives a new file, so each is dropped."""

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` converting the colors."""
        return stage_json(
            self.operation, {"target": self.target, "dropSignatures": self.drop_signatures}
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the conversion reads only the PDFs it converts."""
        return ()

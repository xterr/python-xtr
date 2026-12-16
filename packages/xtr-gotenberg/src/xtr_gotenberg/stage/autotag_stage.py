"""The stage tagging an untagged PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["AutotagStage"]


@final
@dataclass(frozen=True, slots=True)
class AutotagStage:
    """Infer a structure tree for each untagged PDF, so assistive technology can read it."""

    operation: ClassVar[StageOperation] = StageOperation.AUTOTAG

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` tagging the PDFs."""
        return stage_json(self.operation, {})

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: tagging reads only the PDFs it tags."""
        return ()

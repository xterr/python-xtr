"""The stage removing an embedded file from each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import MissingRequiredFieldError

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["DetachStage"]


@final
@dataclass(frozen=True, slots=True)
class DetachStage:
    """Remove a file embedded in each PDF."""

    operation: ClassVar[StageOperation] = StageOperation.DETACH

    name: str
    """The name the PDF lists the file under."""

    def __post_init__(self) -> None:
        """Refuse an empty name, which Gotenberg answers with a 400.

        Raises:
            MissingRequiredFieldError: When ``name`` is empty.
        """
        if not self.name:
            raise MissingRequiredFieldError(
                "The detach stage needs the name of the embedded file to remove"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` removing the file."""
        return stage_json(self.operation, {"name": self.name})

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the stage names a file inside the PDFs, not an upload."""
        return ()

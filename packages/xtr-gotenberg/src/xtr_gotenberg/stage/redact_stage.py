"""The stage redacting regions of the pages of each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import MissingRequiredFieldError
from xtr_gotenberg.value_object import RedactionRegion

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["RedactStage"]


@final
@dataclass(frozen=True, slots=True)
class RedactStage:
    """Remove the content under regions of the pages of each PDF, not merely cover it."""

    operation: ClassVar[StageOperation] = StageOperation.REDACT

    regions: tuple[RedactionRegion, ...]

    _: KW_ONLY

    drop_signatures: bool | None = None
    """Lets a signed PDF be redacted: no signature survives a new file, so each is dropped."""

    def __post_init__(self) -> None:
        """Refuse a redaction of nothing, which Gotenberg answers with a 400.

        Raises:
            MissingRequiredFieldError: When ``regions`` is empty.
        """
        if not self.regions:
            raise MissingRequiredFieldError("The redact stage needs at least one region to redact")

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` redacting the regions."""
        return stage_json(
            self.operation,
            {
                "regions": [region.to_json() for region in self.regions],
                "dropSignatures": self.drop_signatures,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the regions travel in the stage itself."""
        return ()

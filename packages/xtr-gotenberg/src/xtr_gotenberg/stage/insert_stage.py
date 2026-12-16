"""The stage inserting the pages of another PDF into each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._file_reference import file_reference
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import JsonValue

__all__ = ["InsertStage"]


@final
@dataclass(frozen=True, slots=True)
class InsertStage:
    """Insert the pages of an uploaded PDF — a cover, an annex — into each PDF."""

    operation: ClassVar[StageOperation] = StageOperation.INSERT

    source: MultipartFile
    """The PDF whose pages are inserted, uploaded with the stage."""

    _: KW_ONLY

    at: int | None = None
    """The page the insertion follows; 0, the default, inserts before the first page."""

    source_pages: str | None = None
    """The pages of ``source`` to insert, such as ``"1-2"``; every one when left out."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be extended: no signature survives a new file, so each is dropped."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a source it cannot find, a place before the first page.

        Raises:
            InvalidBuilderConfigurationError: When ``source`` has no name left once sanitized,
                or ``at`` is below 0.
        """
        _ = file_reference(self.source)
        if self.at is not None and self.at < 0:
            raise InvalidBuilderConfigurationError(
                f"The insert stage's at must be 0 or a page number, got {self.at}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` inserting the pages, naming the source as uploaded."""
        return stage_json(
            self.operation,
            {
                "source": file_reference(self.source),
                "at": self.at,
                "sourcePages": self.source_pages,
                "dropSignatures": self.drop_signatures,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return the source, which the request uploads for the stage to find."""
        return (self.source,)

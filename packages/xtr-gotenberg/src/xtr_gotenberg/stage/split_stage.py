"""The stage splitting each PDF into several."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["SplitStage"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SplitStage:
    """Split each PDF into several, which come back in a ZIP archive.

    Either in chunks of ``every`` pages, or one PDF per item of ``ranges``. Gotenberg takes one
    of the two, never both.
    """

    operation: ClassVar[StageOperation] = StageOperation.SPLIT

    every: int | None = None
    """The number of pages of each chunk; the last one holds what is left."""

    ranges: tuple[str, ...] | None = None
    """The pages of each PDF to make, one item each, such as ``("1-3", "4", "5,7")``."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be split: no signature survives a new file, so each is dropped."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: no way to split, a chunk of no page, a blank range.

        Raises:
            MissingRequiredFieldError: When neither ``every`` nor a range is given.
            InvalidBuilderConfigurationError: When ``every`` is below 1, or a range is blank.
        """
        if self.every is None and not self.ranges:
            raise MissingRequiredFieldError(
                "The split stage needs every or ranges: the pages of each chunk, or the "
                "pages of each PDF to make"
            )
        if self.every is not None and self.every < 1:
            raise InvalidBuilderConfigurationError(
                f"The split stage's every must be 1 or more, got {self.every}"
            )
        if any(not pages.strip() for pages in self.ranges or ()):
            raise InvalidBuilderConfigurationError(
                f"The split stage's ranges must each select pages, such as '1-3', got {self.ranges}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` splitting the PDFs."""
        ranges: list[JsonValue] | None = None if self.ranges is None else [*self.ranges]
        return stage_json(
            self.operation,
            {"every": self.every, "ranges": ranges, "dropSignatures": self.drop_signatures},
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: a split reads only the PDFs it splits."""
        return ()

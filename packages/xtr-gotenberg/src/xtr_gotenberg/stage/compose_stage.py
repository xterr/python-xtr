"""The stage laying the pages of the PDFs out on new pages."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import PaperSize, StageOperation, Unit
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError
from xtr_gotenberg.value_object import Placement

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["ComposeStage"]


@final
@dataclass(frozen=True, slots=True)
class ComposeStage:
    """Draw pages of the PDFs on new pages of a chosen size, and make one PDF of them.

    How several pages go on one sheet — two-up, a booklet, labels. The page is sized by
    ``paper_size``, by ``paper_width`` and ``paper_height``, or by a named size one of whose
    sides is overridden.
    """

    operation: ClassVar[StageOperation] = StageOperation.COMPOSE

    placements: tuple[Placement, ...]
    """Where each page drawn goes; every PDF is placed at least once."""

    _: KW_ONLY

    paper_size: PaperSize | None = None
    paper_width: str | None = None
    """A length, such as ``"8.5in"`` or ``"210mm"``; a bare number is in inches."""

    paper_height: str | None = None
    """A length, such as ``"11in"`` or ``"297mm"``; a bare number is in inches."""

    drop_signatures: bool | None = None
    """Lets a signed PDF be composed: no signature survives a new file, so each is dropped."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a page without a size, nothing placed on it.

        Raises:
            MissingRequiredFieldError: When neither ``paper_size`` nor both sides are given,
                or ``placements`` is empty.
            InvalidBuilderConfigurationError: When a side is not a length greater than 0.
        """
        if self.paper_size is None and (self.paper_width is None or self.paper_height is None):
            raise MissingRequiredFieldError(
                "The compose stage needs the size of its pages: paper_size, or both "
                "paper_width and paper_height"
            )
        for side, length in (
            ("paper_width", self.paper_width),
            ("paper_height", self.paper_height),
        ):
            if length is not None and Unit.parse(length)[0] <= 0:
                raise InvalidBuilderConfigurationError(
                    f"The compose stage's {side} must be a length greater than 0, got {length!r}"
                )
        if not self.placements:
            raise MissingRequiredFieldError(
                "The compose stage needs at least one placement: a page drawn on a new page"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` composing the pages."""
        return stage_json(
            self.operation,
            {
                "paperSize": self.paper_size,
                "paperWidth": self.paper_width,
                "paperHeight": self.paper_height,
                "placements": [placement.to_json() for placement in self.placements],
                "dropSignatures": self.drop_signatures,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the placements draw from the PDFs being composed."""
        return ()

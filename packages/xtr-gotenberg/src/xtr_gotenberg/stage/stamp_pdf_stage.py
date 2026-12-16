"""The stage stamping a page of another PDF over the pages of each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import StageOperation, StampPosition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._file_reference import file_reference
from ._option_checks import check_opacity
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import JsonValue

__all__ = ["StampPdfStage"]


@final
@dataclass(frozen=True, slots=True)
class StampPdfStage:
    """Stamp a page of an uploaded PDF — a letterhead, a vector logo — over pages of each PDF.

    Coordinates are in points from the bottom-left corner of the page, or offsets from
    ``position`` when it is given.
    """

    operation: ClassVar[StageOperation] = StageOperation.STAMP_PDF

    source: MultipartFile
    """The PDF holding the stamp, uploaded with the stage."""

    _: KW_ONLY

    source_page: int | None = None
    """The page of ``source`` to stamp, counted from 1; the first when left out."""

    pages: str | None = None
    """The pages to stamp, such as ``"1"``; every page when left out."""

    x: float | None = None
    y: float | None = None
    position: StampPosition | None = None
    scale: float | None = None
    """The size of the stamp against its page; 1 when left out."""

    opacity: float | None = None
    """From 0 to 1; opaque when left out."""

    rotation: float | None = None
    """Degrees counter-clockwise."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a source it cannot find, no page, no size.

        Raises:
            InvalidBuilderConfigurationError: When ``source`` has no name left once sanitized,
                ``source_page`` is below 1, ``scale`` is 0 or less, or ``opacity`` is outside
                0 to 1.
        """
        _ = file_reference(self.source)
        if self.source_page is not None and self.source_page < 1:
            raise InvalidBuilderConfigurationError(
                f"The stamp-pdf stage's source_page must be a page of 1 or more, got "
                f"{self.source_page}"
            )
        if self.scale is not None and self.scale <= 0:
            raise InvalidBuilderConfigurationError(
                f"The stamp-pdf stage's scale must be greater than 0, got {self.scale:g}"
            )
        check_opacity(self.operation, self.opacity)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` stamping the page, naming the source as uploaded."""
        return stage_json(
            self.operation,
            {
                "source": file_reference(self.source),
                "sourcePage": self.source_page,
                "pages": self.pages,
                "x": self.x,
                "y": self.y,
                "position": self.position,
                "scale": self.scale,
                "opacity": self.opacity,
                "rotation": self.rotation,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return the source, which the request uploads for the stage to find."""
        return (self.source,)

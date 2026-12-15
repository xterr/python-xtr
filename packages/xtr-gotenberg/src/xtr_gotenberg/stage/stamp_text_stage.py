"""The stage stamping a line of text over the pages of each PDF."""

from __future__ import annotations

import re
from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, Final, final

from xtr_gotenberg.enumeration import StageOperation, StampPosition, StandardFont
from xtr_gotenberg.exception import InvalidBuilderConfigurationError, MissingRequiredFieldError

from ._option_checks import check_opacity
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["StampTextStage"]

_COLOR: Final = re.compile(r"#[0-9A-Fa-f]{6}")


@final
@dataclass(frozen=True, slots=True)
class StampTextStage:
    """Stamp a line of text — ``DRAFT``, a reference — over pages of each PDF.

    Coordinates are in points from the bottom-left corner of the page, or offsets from
    ``position`` when it is given.
    """

    operation: ClassVar[StageOperation] = StageOperation.STAMP_TEXT

    text: str

    _: KW_ONLY

    pages: str | None = None
    """The pages to stamp, such as ``"1"``; every page when left out."""

    x: float | None = None
    y: float | None = None
    position: StampPosition | None = None
    font_size: float | None = None
    """In points; 12 when left out."""

    font: StandardFont | None = None
    """Helvetica when left out."""

    color: str | None = None
    """``#rrggbb``; black when left out."""

    opacity: float | None = None
    """From 0 to 1; opaque when left out."""

    rotation: float | None = None
    """Degrees counter-clockwise."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: no text, no size, a color or opacity it cannot read.

        Raises:
            MissingRequiredFieldError: When ``text`` is empty.
            InvalidBuilderConfigurationError: When ``font_size`` is 0 or less, ``color`` is
                not ``#rrggbb``, or ``opacity`` is outside 0 to 1.
        """
        if not self.text:
            raise MissingRequiredFieldError("The stamp-text stage needs the text it stamps")
        if self.font_size is not None and self.font_size <= 0:
            raise InvalidBuilderConfigurationError(
                f"The stamp-text stage's font_size must be greater than 0, got {self.font_size:g}"
            )
        if self.color is not None and _COLOR.fullmatch(self.color) is None:
            raise InvalidBuilderConfigurationError(
                f"The stamp-text stage's color must be a #rrggbb hexadecimal color, got "
                f"{self.color!r}"
            )
        check_opacity(self.operation, self.opacity)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` stamping the text."""
        return stage_json(
            self.operation,
            {
                "text": self.text,
                "pages": self.pages,
                "x": self.x,
                "y": self.y,
                "position": self.position,
                "fontSize": self.font_size,
                "font": self.font,
                "color": self.color,
                "opacity": self.opacity,
                "rotation": self.rotation,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the text and its font travel in the stage itself."""
        return ()

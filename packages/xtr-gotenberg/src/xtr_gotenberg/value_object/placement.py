"""Where a composed page draws a page of an uploaded PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from .json_value import JsonValue

__all__ = ["Placement"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class Placement:
    """Where a composed page draws a page of an uploaded PDF — to lay out several on one sheet.

    Positions are in points from the bottom-left corner of the new page. Every uploaded PDF must
    be placed at least once.
    """

    source: str | None = None
    """The filename of the uploaded PDF to draw from; left out when only one is uploaded."""

    source_page: int = 1
    """The page of the source to draw, counted from 1."""

    page: int = 1
    """The new page to draw on, counted from 1."""

    x: float = 0.0
    y: float = 0.0
    scale: float = 1.0
    rotation: float = 0.0
    """In degrees, counter-clockwise around ``x`` and ``y``."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a page before the first, or a scale of 0 or less."""
        if self.source_page < 1 or self.page < 1 or self.scale <= 0:
            raise InvalidBuilderConfigurationError(
                "A placement needs a source page and a page of 1 or more and a positive scale, "
                f"got source page {self.source_page}, page {self.page} and scale {self.scale:g}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of the ``placements`` form field drawing this page."""
        item: dict[str, JsonValue] = {
            "sourcePage": self.source_page,
            "page": self.page,
            "x": self.x,
            "y": self.y,
            "scale": self.scale,
            "rotation": self.rotation,
        }
        if self.source is not None:
            item["source"] = self.source
        return item

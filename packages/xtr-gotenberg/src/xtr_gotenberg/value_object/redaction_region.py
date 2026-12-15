"""A rectangle of a page whose content is redacted."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, final

from xtr_gotenberg.exception import InvalidBuilderConfigurationError

if TYPE_CHECKING:
    from .json_value import JsonValue

__all__ = ["RedactionRegion"]


@final
@dataclass(frozen=True, slots=True)
class RedactionRegion:
    """A rectangle of a page whose content redaction removes, not merely covers.

    Measured in points from the bottom-left corner of the page, as PDF pages are.
    """

    page: int
    """The page, counted from 1."""

    x: float
    y: float
    width: float
    height: float

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: a page before the first, or an empty rectangle."""
        if self.page < 1 or self.width <= 0 or self.height <= 0:
            raise InvalidBuilderConfigurationError(
                "A redaction region needs a page of 1 or more and a positive width and height, "
                f"got page {self.page}, width {self.width:g} and height {self.height:g}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of the ``regions`` form field redacting this rectangle."""
        return {
            "page": self.page,
            "x": self.x,
            "y": self.y,
            "width": self.width,
            "height": self.height,
        }

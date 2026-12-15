"""The defaults of every builder stamping a line of text over the pages of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, final

from xtr_gotenberg.builder.pdf import StampTextPdfBuilder
from xtr_gotenberg.enumeration import StampPosition, StandardFont

from ._option_checks import COLOR, check_above, check_between, check_text
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["StampTextPdfOptionsConfig"]

_OPACITIES: Final = (0, 1)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class StampTextPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder stamping a line of text over the pages of each PDF.

    Set on each builder ``pdf().stamp_text()`` makes, before the code making it sets anything.
    """

    builder_class = StampTextPdfBuilder

    x: float | None = None
    y: float | None = None
    position: StampPosition | None = None
    font_size: float | None = None
    font: StandardFont | None = None
    color: str | None = None
    opacity: float | None = None
    rotation: float | None = None

    def __post_init__(self) -> None:
        """Refuse a size, a color or an opacity Gotenberg cannot read, as the stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``font_size`` is 0 or less, ``color`` is not
                ``#rrggbb``, or ``opacity`` is outside 0 to 1.
        """
        check_above(self, "font_size", 0)
        check_text(self, "color", COLOR)
        check_between(self, "opacity", _OPACITIES)

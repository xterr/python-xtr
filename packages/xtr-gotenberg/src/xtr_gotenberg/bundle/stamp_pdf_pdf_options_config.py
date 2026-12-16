"""The defaults of every builder stamping a page of another PDF over the pages of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, final

from xtr_gotenberg.builder.pdf import StampPdfPdfBuilder
from xtr_gotenberg.enumeration import StampPosition

from ._option_checks import check_above, check_between
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["StampPdfPdfOptionsConfig"]

_OPACITIES: Final = (0, 1)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class StampPdfPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder stamping a page of another PDF over the pages of each PDF.

    Set on each builder ``pdf().stamp_pdf()`` makes, before the code making it sets anything.
    """

    builder_class = StampPdfPdfBuilder

    x: float | None = None
    y: float | None = None
    position: StampPosition | None = None
    scale: float | None = None
    opacity: float | None = None
    rotation: float | None = None

    def __post_init__(self) -> None:
        """Refuse a scale or an opacity Gotenberg cannot apply, as the stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``scale`` is 0 or less, or ``opacity`` is outside
                0 to 1.
        """
        check_above(self, "scale", 0)
        check_between(self, "opacity", _OPACITIES)

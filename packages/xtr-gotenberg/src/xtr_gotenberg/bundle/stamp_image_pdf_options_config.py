"""The defaults of every builder stamping an image over the pages of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, final

from xtr_gotenberg.builder.pdf import StampImagePdfBuilder
from xtr_gotenberg.enumeration import StampPosition

from ._option_checks import check_between
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["StampImagePdfOptionsConfig"]

_OPACITIES: Final = (0, 1)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class StampImagePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder stamping an image over the pages of each PDF.

    Set on each builder ``pdf().stamp_image()`` makes, before the code making it sets anything.
    """

    builder_class = StampImagePdfBuilder

    x: float | None = None
    y: float | None = None
    position: StampPosition | None = None
    width: float | None = None
    height: float | None = None
    opacity: float | None = None
    rotation: float | None = None

    def __post_init__(self) -> None:
        """Refuse an opacity Gotenberg cannot apply, as the stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``opacity`` is outside 0 to 1.
        """
        check_between(self, "opacity", _OPACITIES)

"""The defaults of every builder turning the pages of each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, final

from xtr_gotenberg.builder.pdf import RotatePdfBuilder

from ._option_checks import is_set, refused
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["RotatePdfOptionsConfig"]

_QUARTER_TURN: Final = 90


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RotatePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder turning the pages of each PDF.

    Set on each builder ``pdf().rotate()`` makes, before the code making it sets anything.
    """

    builder_class = RotatePdfBuilder

    angle: int | None = None

    def __post_init__(self) -> None:
        """Refuse an angle that is no quarter turn, as the rotate stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``angle`` is not a multiple of 90.
        """
        if is_set(self.angle) and self.angle % _QUARTER_TURN:
            raise refused(self, "angle", "must be a multiple of 90")

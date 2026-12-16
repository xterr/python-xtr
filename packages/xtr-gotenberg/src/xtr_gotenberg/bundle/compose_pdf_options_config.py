"""The defaults of every builder laying the pages of the PDFs out on new pages."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, final

from xtr_gotenberg.builder.pdf import ComposePdfBuilder
from xtr_gotenberg.enumeration import PaperSize

from ._option_checks import length_of, refused
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["ComposePdfOptionsConfig"]

_SIDES: Final = ("paper_width", "paper_height")


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ComposePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder laying the pages of the PDFs out on new pages.

    Set on each builder ``pdf().compose()`` makes, before the code making it sets anything.
    """

    builder_class = ComposePdfBuilder

    paper_size: PaperSize | None = None
    paper_width: str | None = None
    paper_height: str | None = None
    drop_signatures: bool | None = None

    def __post_init__(self) -> None:
        """Refuse a side of the page that is no length, as the compose stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``paper_width`` or ``paper_height`` is no length,
                or not one greater than 0.
        """
        for side in _SIDES:
            length = length_of(self, side)
            if length is not None and length <= 0:
                raise refused(self, side, "must be a length greater than 0")

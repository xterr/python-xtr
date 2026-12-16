"""The defaults of every builder splitting each PDF into several."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import SplitPdfBuilder

from ._option_checks import check_at_least
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["SplitPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SplitPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder splitting each PDF into several.

    Set on each builder ``pdf().split()`` makes, before the code making it sets anything.
    """

    builder_class = SplitPdfBuilder

    every: int | None = None
    drop_signatures: bool | None = None

    def __post_init__(self) -> None:
        """Refuse chunks of no page, as the split stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``every`` is below 1.
        """
        check_at_least(self, "every", 1)

"""The defaults of every builder timestamping each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import TimestampPdfBuilder

from ._option_checks import HTTP_URL, check_text
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["TimestampPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class TimestampPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder timestamping each PDF.

    Set on each builder ``pdf().timestamp()`` makes, before the code making it sets anything.
    """

    builder_class = TimestampPdfBuilder

    timestamp_url: str | None = None

    def __post_init__(self) -> None:
        """Refuse a timestamp authority Gotenberg cannot reach, as the stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``timestamp_url`` is not an absolute ``http`` or
                ``https`` URL.
        """
        check_text(self, "timestamp_url", HTTP_URL)

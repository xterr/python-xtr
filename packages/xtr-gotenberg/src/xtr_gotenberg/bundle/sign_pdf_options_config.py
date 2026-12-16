"""The defaults of every builder signing each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import SignPdfBuilder

from ._option_checks import HTTP_URL, check_text
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["SignPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SignPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder signing each PDF.

    Set on each builder ``pdf().sign()`` makes, before the code making it sets anything.
    """

    builder_class = SignPdfBuilder

    reason: str | None = None
    location: str | None = None
    contact_info: str | None = None
    name: str | None = None
    pades: bool | None = None
    timestamp_url: str | None = None

    def __post_init__(self) -> None:
        """Refuse a timestamp authority Gotenberg cannot reach, as the stage does.

        Raises:
            InvalidBuilderConfigurationError: When ``timestamp_url`` is not an absolute ``http`` or
                ``https`` URL.
        """
        check_text(self, "timestamp_url", HTTP_URL)

"""The defaults of every builder repairing each PDF to a conformance profile."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import RemediatePdfBuilder
from xtr_gotenberg.enumeration import RemediationProfile

from ._option_checks import check_profiles
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["RemediatePdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RemediatePdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder repairing each PDF to a conformance profile.

    Set on each builder ``pdf().remediate()`` makes, before the code making it sets anything.
    """

    builder_class = RemediatePdfBuilder

    profile: tuple[RemediationProfile, ...] | None = None
    language: str | None = None
    aggressive: bool | None = None
    figure_alt_text: str | None = None
    drop_signatures: bool | None = None

    def __post_init__(self) -> None:
        """Refuse profiles no PDF conforms to at once, as the builder and the stage do.

        Raises:
            InvalidBuilderConfigurationError: When ``profile`` holds more than two profiles, or two
                that are no pair.
        """
        check_profiles(self, "profile")

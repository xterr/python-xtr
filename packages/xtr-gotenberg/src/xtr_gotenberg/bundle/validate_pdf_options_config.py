"""The defaults of every builder checking each PDF against a conformance profile."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import ValidatePdfBuilder
from xtr_gotenberg.enumeration import RemediationProfile

from ._option_checks import check_profiles
from ._pdf_read_options_config import PdfReadOptionsConfig

__all__ = ["ValidatePdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class ValidatePdfOptionsConfig(PdfReadOptionsConfig):
    """The defaults of every builder checking each PDF against a conformance profile.

    Set on each builder ``pdf().validate()`` makes, before the code making it sets anything.
    """

    builder_class = ValidatePdfBuilder

    profile: tuple[RemediationProfile, ...] | None = None

    def __post_init__(self) -> None:
        """Refuse profiles no PDF conforms to at once, as the builder does.

        Raises:
            InvalidBuilderConfigurationError: When ``profile`` holds more than two profiles, or two
                that are no pair.
        """
        check_profiles(self, "profile")

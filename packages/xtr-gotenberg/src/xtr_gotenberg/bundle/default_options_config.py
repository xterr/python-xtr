"""The defaults every builder starts from, before the code making it sets anything."""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import final

from .pdf_default_options_config import PdfDefaultOptionsConfig
from .screenshot_default_options_config import ScreenshotDefaultOptionsConfig

__all__ = ["DefaultOptionsConfig"]


@final
@dataclass(frozen=True, slots=True)
class DefaultOptionsConfig:
    """The defaults every builder starts from, before the code making it sets anything.

    Attributes:
        pdf: The defaults of the builders making or reading a PDF, by facade method.
        screenshot: The defaults of the builders taking a screenshot, by facade method.
        webhook: The name of a configured webhook every builder taking one names unless its
            own defaults name another, so every document is delivered there; ``None`` names
            none, and each document comes back in the answer.
    """

    pdf: PdfDefaultOptionsConfig = field(default_factory=PdfDefaultOptionsConfig)
    screenshot: ScreenshotDefaultOptionsConfig = field(
        default_factory=ScreenshotDefaultOptionsConfig
    )
    webhook: str | None = None

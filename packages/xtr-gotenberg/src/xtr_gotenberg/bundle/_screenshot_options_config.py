"""The defaults of every builder capturing a page through Chromium."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final

from xtr_gotenberg.enumeration import ScreenshotFormat

from ._chromium_options_config import ChromiumOptionsConfig
from ._option_checks import check_between, check_finite

__all__ = ["ScreenshotOptionsConfig"]

_QUALITIES: Final = (1, 100)


@dataclass(frozen=True, slots=True, kw_only=True)
class ScreenshotOptionsConfig(ChromiumOptionsConfig):
    """The defaults of every builder capturing a page through Chromium.

    Those of every Chromium page, and the window the page is laid out in, what of it is
    captured, and the image it gives.
    """

    width: int | None = None
    height: int | None = None
    clip: bool | None = None
    selector: str | None = None
    format: ScreenshotFormat | None = None
    quality: int | None = None
    omit_background: bool | None = None
    optimize_for_speed: bool | None = None
    device_scale_factor: float | None = None

    def __post_init__(self) -> None:
        """Refuse what the builder refuses: a quality or a scale factor Gotenberg cannot read.

        Raises:
            InvalidBuilderConfigurationError: When the quality is outside 1 to 100, the scale
                factor is not finite, or a Chromium page option is refused.
        """
        super().__post_init__()
        check_between(self, "quality", _QUALITIES)
        check_finite(self, "device_scale_factor")

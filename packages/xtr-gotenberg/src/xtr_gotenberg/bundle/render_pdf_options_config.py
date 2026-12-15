"""The defaults of every builder drawing the pages of each PDF as images."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Final, final

from xtr_gotenberg.builder.pdf import RenderPdfBuilder
from xtr_gotenberg.enumeration import RenderFormat
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._option_checks import check_at_least, check_between, is_set
from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["RenderPdfOptionsConfig"]

_QUALITIES: Final = (1, 100)
_QUALITYLESS_FORMATS: Final = (None, RenderFormat.PNG)


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RenderPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder drawing the pages of each PDF as images.

    Set on each builder ``pdf().render()`` makes, before the code making it sets anything.
    """

    builder_class = RenderPdfBuilder

    dpi: int | None = None
    format: RenderFormat | None = None
    quality: int | None = None

    def __post_init__(self) -> None:
        """Refuse what the render stage refuses: no resolution, a quality it cannot apply.

        Raises:
            InvalidBuilderConfigurationError: When ``dpi`` is below 1, or ``quality`` is outside 1
                to 100 or given without ``format=RenderFormat.JPEG``.
        """
        check_at_least(self, "dpi", 1)
        check_between(self, "quality", _QUALITIES)
        if is_set(self.quality) and self.format in _QUALITYLESS_FORMATS:
            raise InvalidBuilderConfigurationError(
                f"{type(self).__name__}.quality needs format=jpeg: Gotenberg applies a "
                "quality to JPEG images only"
            )

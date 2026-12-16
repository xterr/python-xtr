"""The stage drawing the pages of each PDF as images."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Final, assert_never, final

from xtr_gotenberg.enumeration import RenderFormat, StageOperation
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["RenderStage"]

_LOWEST_QUALITY: Final = 1
_HIGHEST_QUALITY: Final = 100


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class RenderStage:
    """Draw pages of each PDF as images, added to what the request answers with.

    Gotenberg runs it only among the last stages, once the PDFs are final. A single image comes
    back as it is; several outputs, in a ZIP archive.
    """

    operation: ClassVar[StageOperation] = StageOperation.RENDER

    pages: str | None = None
    """The pages to draw, such as ``"1"``; every page when left out."""

    dpi: int | None = None
    """The resolution; 150 when left out."""

    format: RenderFormat | None = None
    """PNG when left out."""

    quality: int | None = None
    """From 1 to 100, for JPEG only; 100 when left out."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: no resolution, a quality it cannot apply.

        Raises:
            InvalidBuilderConfigurationError: When ``dpi`` is below 1, or ``quality`` is given
                for PNG or outside 1 to 100.
        """
        if self.dpi is not None and self.dpi < 1:
            raise InvalidBuilderConfigurationError(
                f"The render stage's dpi must be 1 or more, got {self.dpi}"
            )
        if self.quality is None:
            return
        match self.format:
            case None | RenderFormat.PNG:
                raise InvalidBuilderConfigurationError(
                    "The render stage's quality only applies to the jpeg format"
                )
            case RenderFormat.JPEG:
                if not _LOWEST_QUALITY <= self.quality <= _HIGHEST_QUALITY:
                    raise InvalidBuilderConfigurationError(
                        f"The render stage's quality must be from 1 to 100, got {self.quality}"
                    )
            case _:  # pragma: no cover -- exhaustive over RenderFormat
                assert_never(self.format)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` drawing the pages."""
        return stage_json(
            self.operation,
            {
                "pages": self.pages,
                "dpi": self.dpi,
                "format": self.format,
                "quality": self.quality,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: rendering reads only the PDFs it draws."""
        return ()

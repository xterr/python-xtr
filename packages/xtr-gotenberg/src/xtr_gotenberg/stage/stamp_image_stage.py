"""The stage stamping an image over the pages of each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, Final, final

from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.enumeration import StageOperation, StampImageExtension, StampPosition
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._file_reference import file_reference
from ._option_checks import check_opacity
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import JsonValue

__all__ = ["StampImageStage"]

_EXTENSIONS: Final = frozenset(extension.value for extension in StampImageExtension)


@final
@dataclass(frozen=True, slots=True)
class StampImageStage:
    """Stamp an uploaded PNG or JPEG image — a logo, a seal — over pages of each PDF.

    Coordinates and sizes are in points, from the bottom-left corner of the page, or offsets
    from ``position`` when it is given.
    """

    operation: ClassVar[StageOperation] = StageOperation.STAMP_IMAGE

    image: MultipartFile
    """The image, uploaded with the stage; Gotenberg tells its type by its extension."""

    _: KW_ONLY

    pages: str | None = None
    """The pages to stamp, such as ``"1"``; every page when left out."""

    x: float | None = None
    y: float | None = None
    position: StampPosition | None = None
    width: float | None = None
    height: float | None = None
    opacity: float | None = None
    """From 0 to 1; opaque when left out."""

    rotation: float | None = None
    """Degrees counter-clockwise."""

    def __post_init__(self) -> None:
        """Refuse what Gotenberg refuses: an image it cannot find or tell the type of.

        Raises:
            InvalidBuilderConfigurationError: When ``image`` has no name left once sanitized,
                its extension is not ``.png``, ``.jpg`` or ``.jpeg``, in any case, or
                ``opacity`` is outside 0 to 1.
        """
        name = file_reference(self.image)
        _, dot, extension = name.rpartition(".")
        if not dot or f".{extension}".lower() not in _EXTENSIONS:
            *others, last = StampImageExtension
            raise InvalidBuilderConfigurationError(
                f"The stamp-image stage's image must be a {', '.join(others)} or {last} file, "
                f"got {name!r}"
            )
        check_opacity(self.operation, self.opacity)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` stamping the image, naming it as uploaded."""
        return stage_json(
            self.operation,
            {
                "image": file_reference(self.image),
                "pages": self.pages,
                "x": self.x,
                "y": self.y,
                "position": self.position,
                "width": self.width,
                "height": self.height,
                "opacity": self.opacity,
                "rotation": self.rotation,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return the image, which the request uploads for the stage to find."""
        return (self.image,)

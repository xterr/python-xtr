"""The stage turning the pages of each PDF."""

from __future__ import annotations

from dataclasses import KW_ONLY, dataclass
from typing import TYPE_CHECKING, ClassVar, Final, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["RotateStage"]

_QUARTER_TURN: Final = 90


@final
@dataclass(frozen=True, slots=True)
class RotateStage:
    """Turn pages of each PDF by quarter turns.

    Gotenberg appends the rotation to the PDF as an update rather than rewriting the file, so
    a signed PDF keeps its signatures, and the stage has no ``drop_signatures``.
    """

    operation: ClassVar[StageOperation] = StageOperation.ROTATE

    angle: int
    """Degrees clockwise: a multiple of 90, negative to turn the other way."""

    _: KW_ONLY

    pages: str | None = None
    """The pages to turn, such as ``"1-2"``; every page when left out."""

    def __post_init__(self) -> None:
        """Refuse an angle that is not a quarter turn, which Gotenberg answers with a 400.

        Raises:
            InvalidBuilderConfigurationError: When ``angle`` is not a multiple of 90.
        """
        if self.angle % _QUARTER_TURN:
            raise InvalidBuilderConfigurationError(
                f"The rotate stage's angle must be a multiple of 90, got {self.angle}"
            )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` turning the pages."""
        return stage_json(self.operation, {"angle": self.angle, "pages": self.pages})

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: a rotation reads only the PDFs it turns."""
        return ()

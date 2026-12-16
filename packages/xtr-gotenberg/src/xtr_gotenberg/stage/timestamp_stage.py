"""The stage timestamping each PDF."""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, final

from xtr_gotenberg.enumeration import StageOperation

from ._option_checks import check_http_url
from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["TimestampStage"]


@final
@dataclass(frozen=True, slots=True)
class TimestampStage:
    """Add a document timestamp from an RFC 3161 authority to each PDF.

    It proves the PDF existed as it is at that moment, signed or not.
    """

    operation: ClassVar[StageOperation] = StageOperation.TIMESTAMP

    timestamp_url: str
    """The authority, an absolute ``http`` or ``https`` URL."""

    def __post_init__(self) -> None:
        """Refuse an authority Gotenberg cannot reach, which it answers with a 400.

        Raises:
            InvalidBuilderConfigurationError: When ``timestamp_url`` is not an absolute
                ``http`` or ``https`` URL.
        """
        check_http_url(self.operation, "timestamp_url", self.timestamp_url)

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` timestamping the PDFs."""
        return stage_json(self.operation, {"timestampUrl": self.timestamp_url})

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the authority is reached by Gotenberg itself."""
        return ()

"""The stage writing the document information of each PDF."""

from __future__ import annotations

import re
from dataclasses import dataclass
from typing import TYPE_CHECKING, ClassVar, Final, final

from xtr_gotenberg.enumeration import StageOperation
from xtr_gotenberg.exception import InvalidBuilderConfigurationError

from ._stage_json import stage_json

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.value_object import JsonValue

__all__ = ["SetMetadataStage"]

_PDF_DATE: Final = re.compile(
    r"D:(\d{4})(\d{2})?(\d{2})?(\d{2})?(\d{2})?(\d{2})?(Z|[+-]\d{2})?(?:'?(\d{2})'?)?",
    re.ASCII,
)
"""``D:YYYYMMDDHHmmSSOHH'mm``: the year, then each later part optional, the offset included."""

_LIMITS: Final = ((1, 12), (1, 31), (0, 23), (0, 59), (0, 59))
"""The values the month, the day, the hours, the minutes and the seconds take."""

_OFFSET_MINUTES: Final = 59


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class SetMetadataStage:
    """Write the document information of each PDF: its title, author and dates.

    Only the entries given are written; the others keep what the PDF holds.
    """

    operation: ClassVar[StageOperation] = StageOperation.SET_METADATA

    title: str | None = None
    author: str | None = None
    subject: str | None = None
    keywords: str | None = None
    creator: str | None = None
    """The application the document was written in."""

    producer: str | None = None
    """The application that made the PDF."""

    creation_date: str | None = None
    """A PDF date, such as ``"D:20261001090000Z"``."""

    mod_date: str | None = None
    """A PDF date, such as ``"D:20261001090000+01'00'"``."""

    def __post_init__(self) -> None:
        """Refuse a date that is not a PDF date, which Gotenberg answers with a 400.

        Raises:
            InvalidBuilderConfigurationError: When a date does not read as ``D:`` followed by
                the year and, each optional, the month, day, hours, minutes, seconds and offset.
        """
        for option, date in (("creation_date", self.creation_date), ("mod_date", self.mod_date)):
            if date is not None and not _is_pdf_date(date):
                raise InvalidBuilderConfigurationError(
                    f"The set-metadata stage's {option} must be a PDF date, such as "
                    f"'D:20261001090000Z', got {date!r}"
                )

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` writing the entries given."""
        return stage_json(
            self.operation,
            {
                "title": self.title,
                "author": self.author,
                "subject": self.subject,
                "keywords": self.keywords,
                "creator": self.creator,
                "producer": self.producer,
                "creationDate": self.creation_date,
                "modDate": self.mod_date,
            },
        )

    def files(self) -> tuple[MultipartFile, ...]:
        """Return no file: the entries travel in the stage itself."""
        return ()


def _is_pdf_date(date: str) -> bool:
    matched = _PDF_DATE.fullmatch(date)
    if matched is None:
        return False
    parts = matched.group(2, 3, 4, 5, 6)
    if any(
        part is not None and not low <= int(part) <= high
        for part, (low, high) in zip(parts, _LIMITS, strict=True)
    ):
        return False
    offset, offset_minutes = matched.group(7, 8)
    # Minutes of an offset come after its hours, never alone.
    return offset_minutes is None or (offset is not None and int(offset_minutes) <= _OFFSET_MINUTES)

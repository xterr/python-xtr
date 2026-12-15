"""One part of the multipart form a request to Gotenberg sent."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final, override

__all__ = ["RecordedPart"]


@final
@dataclass(frozen=True, slots=True)
class RecordedPart:
    """One part of a request's form, as the wire carries it.

    A form field is a part holding text, with no file name and no content type. A file is a
    part of its own, under the field it was sent with — every file of ``files`` one part —
    holding its bytes, and the content type it went out with: the one it was given, or the
    one its name suggests.

    Attributes:
        name: The field the part is sent under.
        file_name: The name of the file it holds; ``None`` for a form field.
        content_type: The type of that file; ``None`` for a form field.
        value: The text of a form field, the bytes of a file.
    """

    name: str
    file_name: str | None
    content_type: str | None
    value: str | bytes

    @override
    def __str__(self) -> str:
        """Return the part as one line of a diff: a file by its name, type and size."""
        if self.file_name is None:
            return f"{self.name} = {self.value!r}"

        size = f"{len(self.value)} bytes"
        return f"{self.name} = file {self.file_name!r} ({self.content_type}, {size})"

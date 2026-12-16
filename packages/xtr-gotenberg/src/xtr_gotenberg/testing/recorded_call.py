"""One request a builder sent to Gotenberg, as a test reads it back."""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass
from typing import final

from ._failure import expected_lines, fail
from .recorded_part import RecordedPart

__all__ = ["RecordedCall"]


@final
@dataclass(frozen=True, slots=True)
class RecordedCall:
    """The route a request went to, its headers and the parts of its form, in order.

    The headers are those the builder set — the name of the file, the trace, the webhook;
    the ``Content-Type`` naming the boundary is the client's, sent with every request alike,
    and is not among them.

    Each check raises an :class:`AssertionError` showing every part or header recorded
    against what the check wanted, as a diff.

    Attributes:
        endpoint: The route, relative to the server: ``forms/pdf/merge``.
        headers: Each header's name and value.
        parts: The parts of the form, in the order they were sent.
    """

    endpoint: str
    headers: Mapping[str, str]
    parts: tuple[RecordedPart, ...]

    def assert_form_field_equals(self, name: str, expected_value: str) -> None:
        """Check the form field ``name`` was sent holding ``expected_value``.

        A field is sent as text whatever it holds: a boolean as ``true``, a list or an object
        as JSON text, as the builder wrote it.

        Raises:
            AssertionError: When it holds anything else, or was not sent.
        """
        wanted = RecordedPart(name, None, None, expected_value)
        if wanted in self.parts:
            return

        lines = [(str(part), part.name == name and part.file_name is None) for part in self.parts]
        fail(
            f'the form field "{name}" sent to "{self.endpoint}" equals "{expected_value}"',
            [line for line, _ in lines],
            expected_lines(lines, str(wanted)),
        )

    def assert_file_part_present(self, name: str, file_name: str) -> None:
        """Check a file named ``file_name`` was sent under the field ``name``.

        The name is the one the file was sent under, which a builder sorting the files by
        call prefixes with its rank: ``000001-a.pdf``.

        Raises:
            AssertionError: When no such file was sent under that field.
        """
        if any(part.name == name and part.file_name == file_name for part in self.parts):
            return

        recorded = [str(part) for part in self.parts]
        fail(
            f'a file "{file_name}" was sent to "{self.endpoint}" under "{name}"',
            recorded,
            [*recorded, f"{name} = file {file_name!r}"],
        )

    def assert_header_equals(self, name: str, expected_value: str) -> None:
        """Check the header ``name``, matched without case, was sent holding ``expected_value``.

        Raises:
            AssertionError: When it holds anything else, or was not sent.
        """
        wanted = name.lower()
        sent = self.headers.items()
        if any(header.lower() == wanted and value == expected_value for header, value in sent):
            return

        lines = [(f"{header}: {value!r}", header.lower() == wanted) for header, value in sent]
        fail(
            f'the header "{name}" sent to "{self.endpoint}" equals "{expected_value}"',
            [line for line, _ in lines],
            expected_lines(lines, f"{name}: {expected_value!r}"),
        )

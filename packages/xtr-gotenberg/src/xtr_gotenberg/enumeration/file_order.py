"""The order the files of a request are taken in."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["FileOrder"]


@unique
class FileOrder(StrEnum):
    """The order the files of a request are taken in — merged, converted, numbered.

    Gotenberg orders the files it receives by name, never by the order they were sent in; to
    keep the order they were given in, each name is prefixed with its rank, which sorts first.
    """

    BY_NAME = "by_name"
    """By filename, numbers in a name compared as numbers: Gotenberg's own order."""

    BY_CALL = "by_call"
    """In the order the files were given to the builder."""

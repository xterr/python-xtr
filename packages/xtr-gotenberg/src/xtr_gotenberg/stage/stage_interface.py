"""What every stage is, whichever operation it runs."""

from __future__ import annotations

from typing import TYPE_CHECKING, ClassVar, Protocol, runtime_checkable

if TYPE_CHECKING:
    from xtr_http_client_contracts import MultipartFile

    from xtr_gotenberg.enumeration import StageOperation
    from xtr_gotenberg.value_object import JsonValue

__all__ = ["StageInterface"]


@runtime_checkable
class StageInterface(Protocol):
    """One operation a PDF goes through, as an item of the ``stages`` a request sends.

    A route that converts documents or edits PDFs runs its stages in order on what it made or
    was given. A stage reading a file of its own — a cover to insert, an image to stamp —
    names the upload by the name Gotenberg keys it by, and hands the file over through
    :meth:`files`, so the builder sending the stage uploads it too.
    """

    operation: ClassVar[StageOperation]
    """The operation the stage runs: its ``op`` key, and the route running it alone.

    A class attribute, so the stage class alone tells which route runs the operation.
    """

    def to_json(self) -> dict[str, JsonValue]:
        """Return the item of ``stages`` running this stage.

        Returns:
            The operation under ``op``, then each option given, under the name Gotenberg
            reads, as a JSON value; an option left out takes Gotenberg's default.
        """
        ...

    def files(self) -> tuple[MultipartFile, ...]:
        """Return the files the stage reads, which the request uploads alongside it."""
        ...

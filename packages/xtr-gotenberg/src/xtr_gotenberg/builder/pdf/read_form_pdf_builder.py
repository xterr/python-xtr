"""The builder reading the form fields of each PDF."""

from __future__ import annotations

from typing import Final, Self, final, override

from ._read_route import ReadRouteBuilder

__all__ = ["ReadFormPdfBuilder"]

_PAGES: Final = "pages"


@final
class ReadFormPdfBuilder(ReadRouteBuilder):
    """Reads the form fields of each PDF: their names, their kinds and what they hold.

    Sends to ``forms/pdf/form``; ``generate()`` hands back the fields found, keyed by the name
    of each PDF, as a list that is empty for a PDF holding none.
    """

    def pages(self, pages: str) -> Self:
        """Read the fields of these pages only; every page by default.

        Not configurable: which pages to read belongs to the document read.

        Args:
            pages: The pages, such as ``"1-3,5"``, ``"odd"`` or ``"last"``.

        Returns:
            This builder.
        """
        self.get_body_bag().set(_PAGES, pages)
        return self

    @property
    @override
    def _endpoint(self) -> str:
        """The route reading the form fields of each PDF."""
        return "forms/pdf/form"

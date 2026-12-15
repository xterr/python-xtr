"""The builder reading the info of each PDF: its pages, its version, how it is built."""

from __future__ import annotations

from typing import final, override

from ._read_route import ReadRouteBuilder

__all__ = ["InfoPdfBuilder"]


@final
class InfoPdfBuilder(ReadRouteBuilder):
    """Reads what each PDF is: its page count, its PDF version, and how it is built.

    Sends to ``forms/pdf/info``; ``generate()`` hands back what was found, keyed by the name
    of each PDF: besides the pages and the version, whether it is encrypted, tagged,
    linearized, signed, and holds form fields.
    """

    @property
    @override
    def _endpoint(self) -> str:
        """The route reading the info of each PDF."""
        return "forms/pdf/info"

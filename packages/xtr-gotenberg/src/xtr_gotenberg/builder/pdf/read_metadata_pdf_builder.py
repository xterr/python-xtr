"""The builder reading the metadata of each PDF."""

from __future__ import annotations

from typing import final, override

from ._read_route import ReadRouteBuilder

__all__ = ["ReadMetadataPdfBuilder"]


@final
class ReadMetadataPdfBuilder(ReadRouteBuilder):
    """Reads the metadata of each PDF: its title, its author, the tools that made it, its dates.

    Sends to ``forms/pdf/metadata``; ``generate()`` hands back what was found, keyed by the
    name of each PDF — subject and keywords too. An entry the PDF does not hold is left out.
    """

    @property
    @override
    def _endpoint(self) -> str:
        """The route reading the metadata of each PDF."""
        return "forms/pdf/metadata"

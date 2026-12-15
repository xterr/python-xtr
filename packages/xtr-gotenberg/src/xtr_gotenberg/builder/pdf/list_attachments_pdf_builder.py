"""The builder listing the files embedded in each PDF."""

from __future__ import annotations

from typing import final, override

from ._read_route import ReadRouteBuilder

__all__ = ["ListAttachmentsPdfBuilder"]


@final
class ListAttachmentsPdfBuilder(ReadRouteBuilder):
    """Lists the files embedded in each PDF, by name and media type, without extracting them.

    Sends to ``forms/pdf/attachments``; ``generate()`` hands back the list, keyed by the name
    of each PDF. To get the files themselves, extract them with the extract-attachments
    builder.
    """

    @property
    @override
    def _endpoint(self) -> str:
        """The route listing the attachments of each PDF."""
        return "forms/pdf/attachments"

"""The builder writing out the files embedded in each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.stage import ExtractAttachmentsStage

from ._stage_options import StageOptionsBuilder

__all__ = ["ExtractAttachmentsPdfBuilder"]


@final
class ExtractAttachmentsPdfBuilder(StageOptionsBuilder, stage=ExtractAttachmentsStage):
    """Writes out the files embedded in each PDF.

    Sends to ``forms/pdf/extract-attachments``, the options of
    :class:`~xtr_gotenberg.stage.ExtractAttachmentsStage`. A single file comes back as it is,
    with its own content type — XML, text, any kind; several, as a ZIP archive. The result's
    content type and file name say which. A PDF holding no file is refused by Gotenberg.
    """

    def name(self, name: str) -> Self:
        """Name the one embedded file to write out; every one by default.

        Args:
            name: The name the PDF lists the file under, such as ``"data.xml"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("name", name)

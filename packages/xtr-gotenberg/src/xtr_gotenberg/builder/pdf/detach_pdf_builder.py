"""The builder removing an embedded file from each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.stage import DetachStage

from ._stage_options import StageOptionsBuilder

__all__ = ["DetachPdfBuilder"]


@final
class DetachPdfBuilder(StageOptionsBuilder, stage=DetachStage):
    """Removes a file embedded in each PDF.

    Sends to ``forms/pdf/detach``, the options of :class:`~xtr_gotenberg.stage.DetachStage`.
    """

    def name(self, name: str) -> Self:
        """Name the embedded file to remove.

        Args:
            name: The name the PDF lists the file under, such as ``"data.xml"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("name", name)

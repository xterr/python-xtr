"""The builder removing pages from each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import DeleteStage

from ._stage_options import StageOptionsBuilder

__all__ = ["DeletePdfBuilder"]


@final
class DeletePdfBuilder(StageOptionsBuilder, stage=DeleteStage):
    """Removes the given pages from each PDF.

    Sends to ``forms/pdf/delete``, the options of :class:`~xtr_gotenberg.stage.DeleteStage`.
    """

    def pages(self, pages: str) -> Self:
        """Say which pages to remove.

        Args:
            pages: Such as ``"2-3"``, ``"even"`` or ``"last"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("pages", pages)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be cut: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

"""The builder keeping some pages of each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import SelectStage

from ._stage_options import StageOptionsBuilder

__all__ = ["SelectPdfBuilder"]


@final
class SelectPdfBuilder(StageOptionsBuilder, stage=SelectStage):
    """Keeps the given pages of each PDF, in the order given, and drops the others.

    Sends to ``forms/pdf/select``, the options of :class:`~xtr_gotenberg.stage.SelectStage`.
    """

    def pages(self, pages: str) -> Self:
        """Say which pages to keep, in which order.

        Args:
            pages: Such as ``"3,1-2"``, ``"odd"`` or ``"last"``.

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

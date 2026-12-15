"""The builder laying the pages of the PDFs out on new pages."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import PaperSize
from xtr_gotenberg.stage import ComposeStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import Placement

__all__ = ["ComposePdfBuilder"]


@final
class ComposePdfBuilder(StageOptionsBuilder, stage=ComposeStage):
    """Draws pages of the PDFs on new pages of a chosen size, and makes one PDF of them.

    How several pages go on one sheet — two-up, a booklet, labels. Sends to
    ``forms/pdf/compose``, the options of :class:`~xtr_gotenberg.stage.ComposeStage`. The page
    is sized by :meth:`paper_size`, by :meth:`paper_width` and :meth:`paper_height`, or by a
    named size one of whose sides is overridden.
    """

    def placements(self, *placements: Placement) -> Self:
        """Say where each page drawn goes, in place of any placements given before.

        Args:
            *placements: Where each page is drawn; every PDF is placed at least once. None
                at all unsets them.

        Returns:
            This builder.
        """
        return self._set_stage_option("placements", placements or None)

    @configuration_node
    def paper_size(self, size: PaperSize) -> Self:
        """Size the new pages by a standard name.

        Args:
            size: Such as :attr:`PaperSize.A4`.

        Returns:
            This builder.
        """
        return self._set_stage_option("paper_size", size)

    @configuration_node
    def paper_width(self, width: str) -> Self:
        """Set the width of the new pages, over that of :meth:`paper_size`.

        Args:
            width: A length, such as ``"8.5in"`` or ``"210mm"``; a bare number is in inches.

        Returns:
            This builder.
        """
        return self._set_stage_option("paper_width", width)

    @configuration_node
    def paper_height(self, height: str) -> Self:
        """Set the height of the new pages, over that of :meth:`paper_size`.

        Args:
            height: A length, such as ``"11in"`` or ``"297mm"``; a bare number is in inches.

        Returns:
            This builder.
        """
        return self._set_stage_option("paper_height", height)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be composed: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

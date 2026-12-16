"""The builder splitting each PDF into several."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import SplitStage

from ._stage_options import StageOptionsBuilder

__all__ = ["SplitPdfBuilder"]


@final
class SplitPdfBuilder(StageOptionsBuilder, stage=SplitStage):
    """Splits each PDF into several, which come back in a ZIP archive.

    Sends to ``forms/pdf/split``, the options of :class:`~xtr_gotenberg.stage.SplitStage`:
    either :meth:`every` or :meth:`ranges`. One of the two is needed; Gotenberg refuses both.
    """

    @configuration_node
    def every(self, pages: int) -> Self:
        """Split in chunks of ``pages`` pages; the last one holds what is left.

        Args:
            pages: The number of pages of each chunk, 1 or more.

        Returns:
            This builder.
        """
        return self._set_stage_option("every", pages)

    def ranges(self, *ranges: str) -> Self:
        """Make one PDF of each range of pages, in place of any ranges given before.

        Args:
            *ranges: The pages of each PDF to make, such as ``"1-3"``, ``"4"`` or ``"5,7"``.
                None at all unsets them.

        Returns:
            This builder.
        """
        return self._set_stage_option("ranges", ranges or None)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be split: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

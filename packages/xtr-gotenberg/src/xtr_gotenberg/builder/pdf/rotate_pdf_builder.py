"""The builder turning the pages of each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import RotateStage

from ._stage_options import StageOptionsBuilder

__all__ = ["RotatePdfBuilder"]


@final
class RotatePdfBuilder(StageOptionsBuilder, stage=RotateStage):
    """Turns pages of each PDF by quarter turns.

    Sends to ``forms/pdf/rotate``, the options of :class:`~xtr_gotenberg.stage.RotateStage`.
    Gotenberg appends the rotation to the PDF rather than rewriting it, so a signed PDF keeps
    its signatures, and there is nothing to drop.
    """

    @configuration_node
    def angle(self, angle: int) -> Self:
        """Say how far to turn the pages.

        Args:
            angle: Degrees clockwise: a multiple of 90, negative to turn the other way.

        Returns:
            This builder.
        """
        return self._set_stage_option("angle", angle)

    def pages(self, pages: str) -> Self:
        """Say which pages to turn; every page by default.

        Args:
            pages: Such as ``"1-2"``.

        Returns:
            This builder.
        """
        return self._set_stage_option("pages", pages)

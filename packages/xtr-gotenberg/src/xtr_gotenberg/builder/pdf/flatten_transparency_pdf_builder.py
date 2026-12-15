"""The builder replacing the transparent content of each PDF with opaque content."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import FlattenTransparencyStage

from ._stage_options import StageOptionsBuilder

__all__ = ["FlattenTransparencyPdfBuilder"]


@final
class FlattenTransparencyPdfBuilder(StageOptionsBuilder, stage=FlattenTransparencyStage):
    """Replaces the transparent content of each PDF with opaque content that looks the same.

    What a print workflow, or a conformance profile, that knows no transparency needs. Sends
    to ``forms/pdf/flatten-transparency``, the options of
    :class:`~xtr_gotenberg.stage.FlattenTransparencyStage`.
    """

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be flattened: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

"""The builder clearing the metadata of each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import ClearMetadataStage

from ._stage_options import StageOptionsBuilder

__all__ = ["ClearMetadataPdfBuilder"]


@final
class ClearMetadataPdfBuilder(StageOptionsBuilder, stage=ClearMetadataStage):
    """Removes the metadata of each PDF: every document information entry and its XMP packet.

    Sends to ``forms/pdf/clear-metadata``, the options of
    :class:`~xtr_gotenberg.stage.ClearMetadataStage`.
    """

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be cleared: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

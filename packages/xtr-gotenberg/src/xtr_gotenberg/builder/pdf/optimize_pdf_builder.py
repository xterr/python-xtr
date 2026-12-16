"""The builder shrinking each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import OptimizeStage

from ._stage_options import StageOptionsBuilder

__all__ = ["OptimizePdfBuilder"]


@final
class OptimizePdfBuilder(StageOptionsBuilder, stage=OptimizeStage):
    """Shrinks each PDF.

    Sends to ``forms/pdf/optimize``, the options of :class:`~xtr_gotenberg.stage.OptimizeStage`.
    Every step runs unless turned off, so a setter is called with ``False`` to skip its step
    — a step that breaks one reader, or costs more time than the bytes it saves.
    """

    @configuration_node
    def object_streams(self, pack: bool = True) -> Self:
        """Say whether the PDF's objects are packed into compressed streams.

        Args:
            pack: Whether they are; ``False`` keeps them readable to tools that do not
                unpack such streams.

        Returns:
            This builder.
        """
        return self._set_stage_option("object_streams", pack)

    @configuration_node
    def dedup(self, dedup: bool = True) -> Self:
        """Say whether objects found more than once are kept once.

        Args:
            dedup: Whether they are.

        Returns:
            This builder.
        """
        return self._set_stage_option("dedup", dedup)

    @configuration_node
    def recompress_images(self, recompress: bool = True) -> Self:
        """Say whether images are compressed again.

        Args:
            recompress: Whether they are; ``False`` leaves each image as it was made.

        Returns:
            This builder.
        """
        return self._set_stage_option("recompress_images", recompress)

    @configuration_node
    def compress_streams(self, compress: bool = True) -> Self:
        """Say whether the content streams left uncompressed are compressed.

        Args:
            compress: Whether they are.

        Returns:
            This builder.
        """
        return self._set_stage_option("compress_streams", compress)

    @configuration_node
    def subset_fonts(self, subset: bool = True) -> Self:
        """Say whether only the glyphs the PDF uses are kept of each embedded font.

        Args:
            subset: Whether they are; ``False`` keeps whole fonts, so the PDF can still be
                edited with characters it does not show yet.

        Returns:
            This builder.
        """
        return self._set_stage_option("subset_fonts", subset)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be optimized: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

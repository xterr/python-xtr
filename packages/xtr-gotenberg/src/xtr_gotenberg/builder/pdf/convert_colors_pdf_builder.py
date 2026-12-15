"""The builder converting the colors of each PDF to one color space."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import ColorTarget
from xtr_gotenberg.stage import ConvertColorsStage

from ._stage_options import StageOptionsBuilder

__all__ = ["ConvertColorsPdfBuilder"]


@final
class ConvertColorsPdfBuilder(StageOptionsBuilder, stage=ConvertColorsStage):
    """Converts every color of each PDF to one color space, as a printer or an archive wants.

    Sends to ``forms/pdf/convert-colors``, the options of
    :class:`~xtr_gotenberg.stage.ConvertColorsStage`. The color space is a configuration
    node, so an application printing to one press can set it once.
    """

    @configuration_node
    def target(self, target: ColorTarget) -> Self:
        """Say which color space to convert to.

        Args:
            target: Such as :attr:`ColorTarget.CMYK`.

        Returns:
            This builder.
        """
        return self._set_stage_option("target", target)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be converted: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

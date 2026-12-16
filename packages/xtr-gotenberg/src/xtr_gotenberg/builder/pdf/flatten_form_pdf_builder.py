"""The builder burning the form fields of each PDF into its pages."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import FlattenFormStage

from ._stage_options import StageOptionsBuilder

__all__ = ["FlattenFormPdfBuilder"]


@final
class FlattenFormPdfBuilder(StageOptionsBuilder, stage=FlattenFormStage):
    """Burns the form fields of each PDF into its pages, where they can no longer be edited.

    Sends to ``forms/pdf/flatten-form``, the options of
    :class:`~xtr_gotenberg.stage.FlattenFormStage`.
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

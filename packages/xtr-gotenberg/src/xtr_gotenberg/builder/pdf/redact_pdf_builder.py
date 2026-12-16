"""The builder redacting regions of the pages of each PDF."""

from __future__ import annotations

from typing import TYPE_CHECKING, Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import RedactStage

from ._stage_options import StageOptionsBuilder

if TYPE_CHECKING:
    from xtr_gotenberg.value_object import RedactionRegion

__all__ = ["RedactPdfBuilder"]


@final
class RedactPdfBuilder(StageOptionsBuilder, stage=RedactStage):
    """Removes the content under regions of the pages of each PDF, not merely covers it.

    Sends to ``forms/pdf/redact``, the options of :class:`~xtr_gotenberg.stage.RedactStage`.
    """

    def regions(self, *regions: RedactionRegion) -> Self:
        """Say which rectangles to redact, in place of any regions given before.

        Args:
            *regions: Each rectangle and the page it is on. None at all unsets them.

        Returns:
            This builder.
        """
        return self._set_stage_option("regions", regions or None)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be redacted: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

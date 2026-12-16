"""The builder timestamping each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import TimestampStage

from ._stage_options import StageOptionsBuilder

__all__ = ["TimestampPdfBuilder"]


@final
class TimestampPdfBuilder(StageOptionsBuilder, stage=TimestampStage):
    """Adds a document timestamp from an RFC 3161 authority to each PDF.

    Sends to ``forms/pdf/timestamp``, the options of
    :class:`~xtr_gotenberg.stage.TimestampStage`. The timestamp proves the PDF existed as it
    is at that moment, signed or not.
    """

    @configuration_node
    def timestamp_url(self, url: str) -> Self:
        """Give the authority Gotenberg asks for the timestamp.

        Args:
            url: The authority, an absolute ``http`` or ``https`` URL.

        Returns:
            This builder.
        """
        return self._set_stage_option("timestamp_url", url)

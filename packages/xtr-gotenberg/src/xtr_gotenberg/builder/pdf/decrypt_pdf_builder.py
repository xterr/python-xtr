"""The builder removing the encryption of each PDF."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.stage import DecryptStage

from ._stage_options import StageOptionsBuilder

__all__ = ["DecryptPdfBuilder"]


@final
class DecryptPdfBuilder(StageOptionsBuilder, stage=DecryptStage):
    """Opens each encrypted PDF with its password and removes the encryption.

    Sends to ``forms/pdf/decrypt``, the options of :class:`~xtr_gotenberg.stage.DecryptStage`.
    The password may not be configured: it belongs to one document, and a configuration
    holding it would show it wherever it is shown.
    """

    def password(self, password: str) -> Self:
        """Give the password the PDFs open with.

        Args:
            password: The user or the owner password.

        Returns:
            This builder.
        """
        return self._set_stage_option("password", password)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be decrypted: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

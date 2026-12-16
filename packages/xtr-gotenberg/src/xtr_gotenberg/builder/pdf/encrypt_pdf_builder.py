"""The builder protecting each PDF with passwords."""

from __future__ import annotations

from typing import Self, final

from xtr_gotenberg.decorator import configuration_node
from xtr_gotenberg.enumeration import EncryptionAlgorithm
from xtr_gotenberg.stage import EncryptStage
from xtr_gotenberg.value_object import EncryptionPermissions

from ._stage_options import StageOptionsBuilder

__all__ = ["EncryptPdfBuilder"]


@final
class EncryptPdfBuilder(StageOptionsBuilder, stage=EncryptStage):
    """Encrypts each PDF, protecting it with a user password, an owner password, or both.

    Sends to ``forms/pdf/encrypt``, the options of :class:`~xtr_gotenberg.stage.EncryptStage`.
    A request without either password is refused before anything is sent, as Gotenberg
    would refuse it.

    How to encrypt — the cipher, the permissions — may be configured for every PDF; the
    passwords may not: they belong to one document, and a configuration holding them would
    show them wherever it is shown.
    """

    def user_password(self, password: str) -> Self:
        """Give the password needed to open the PDF.

        Args:
            password: The password.

        Returns:
            This builder.
        """
        return self._set_stage_option("user_password", password)

    def owner_password(self, password: str) -> Self:
        """Give the password needed to do what the permissions deny.

        Args:
            password: The password.

        Returns:
            This builder.
        """
        return self._set_stage_option("owner_password", password)

    @configuration_node
    def algorithm(self, algorithm: EncryptionAlgorithm) -> Self:
        """Say which cipher encrypts the PDF; AES-256 by default.

        Args:
            algorithm: The cipher. The RC4 ones are weak, kept for readers knowing no other.

        Returns:
            This builder.
        """
        return self._set_stage_option("algorithm", algorithm)

    @configuration_node
    def permissions(self, permissions: EncryptionPermissions) -> Self:
        """Say what a reader without the owner password may do; everything by default.

        Args:
            permissions: The permissions, each denied one named ``False``.

        Returns:
            This builder.
        """
        return self._set_stage_option("permissions", permissions)

    @configuration_node
    def drop_signatures(self, drop: bool = True) -> Self:
        """Let a signed PDF be encrypted: no signature survives a new file, so each is dropped.

        Args:
            drop: Whether signatures are dropped rather than the PDF refused.

        Returns:
            This builder.
        """
        return self._set_stage_option("drop_signatures", drop)

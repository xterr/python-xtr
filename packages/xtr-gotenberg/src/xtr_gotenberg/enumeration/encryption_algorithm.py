"""The ciphers a PDF is encrypted with."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["EncryptionAlgorithm"]


@unique
class EncryptionAlgorithm(StrEnum):
    """The cipher a PDF is encrypted with.

    The RC4 ciphers are weak and kept only for readers that know nothing newer.
    """

    AES_256 = "aes256"
    AES_128 = "aes128"
    RC4_128 = "rc4-128"
    RC4_40 = "rc4-40"

"""The defaults of every builder protecting each PDF with passwords."""

from __future__ import annotations

from dataclasses import dataclass
from typing import final

from xtr_gotenberg.builder.pdf import EncryptPdfBuilder
from xtr_gotenberg.enumeration import EncryptionAlgorithm
from xtr_gotenberg.value_object import EncryptionPermissions

from ._pdf_operation_options_config import PdfOperationOptionsConfig

__all__ = ["EncryptPdfOptionsConfig"]


@final
@dataclass(frozen=True, slots=True, kw_only=True)
class EncryptPdfOptionsConfig(PdfOperationOptionsConfig):
    """The defaults of every builder protecting each PDF with passwords.

    Set on each builder ``pdf().encrypt()`` makes, before the code making it sets anything.
    """

    builder_class = EncryptPdfBuilder

    algorithm: EncryptionAlgorithm | None = None
    permissions: EncryptionPermissions | None = None
    drop_signatures: bool | None = None

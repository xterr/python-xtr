"""The attestation formats a registration may use, each verified by an adapter of its own.

An :class:`AttestationStatementSupportInterface` verifies one format and answers
an :class:`AttestationStatement`; an :class:`AttestationStatementSupportManager`
holds the formats accepted — by default every one the package verifies:
:class:`NoneAttestationStatementSupport`, :class:`PackedAttestationStatementSupport`,
:class:`FidoU2fAttestationStatementSupport`, :class:`TpmAttestationStatementSupport`
and :class:`AppleAttestationStatementSupport`.
"""

from __future__ import annotations

from .apple_attestation_statement_support import AppleAttestationStatementSupport
from .attestation_statement import AttestationStatement
from .attestation_statement_support_interface import AttestationStatementSupportInterface
from .attestation_statement_support_manager import AttestationStatementSupportManager
from .fido_u2f_attestation_statement_support import FidoU2fAttestationStatementSupport
from .none_attestation_statement_support import NoneAttestationStatementSupport
from .packed_attestation_statement_support import PackedAttestationStatementSupport
from .tpm_attestation_statement_support import TpmAttestationStatementSupport

__all__ = [
    "AppleAttestationStatementSupport",
    "AttestationStatement",
    "AttestationStatementSupportInterface",
    "AttestationStatementSupportManager",
    "FidoU2fAttestationStatementSupport",
    "NoneAttestationStatementSupport",
    "PackedAttestationStatementSupport",
    "TpmAttestationStatementSupport",
]

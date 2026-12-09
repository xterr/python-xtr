"""The ``tpm`` attestation format: a key certified by a TPM's attestation authority."""

from __future__ import annotations

from typing import ClassVar, final

from ._fido2_attestation_statement_support import Fido2AttestationStatementSupport

__all__ = ["TpmAttestationStatementSupport"]


@final
class TpmAttestationStatementSupport(Fido2AttestationStatementSupport):
    """Verifies ``tpm`` statements.

    A statement a TPM signs with a key an attestation authority certified for
    that one device. Accepted, and never trusted in this version.
    """

    __slots__ = ()

    # A statement signed with RS1 is verified too: it is never trusted and grants nothing.
    FORMAT: ClassVar[str] = "tpm"

"""The ``fido-u2f`` attestation format: a security key speaking the older protocol."""

from __future__ import annotations

from typing import ClassVar, final

from ._fido2_attestation_statement_support import Fido2AttestationStatementSupport

__all__ = ["FidoU2fAttestationStatementSupport"]


@final
class FidoU2fAttestationStatementSupport(Fido2AttestationStatementSupport):
    """Verifies ``fido-u2f`` statements.

    A statement a U2F security key signs with its attestation key, certified
    in ``x5c``: basic attestation.
    """

    __slots__ = ()

    FORMAT: ClassVar[str] = "fido-u2f"

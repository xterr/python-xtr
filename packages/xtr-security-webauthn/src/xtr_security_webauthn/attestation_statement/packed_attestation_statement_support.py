"""The ``packed`` attestation format: self, or basic under a certificate."""

from __future__ import annotations

from typing import ClassVar, final

from ._fido2_attestation_statement_support import Fido2AttestationStatementSupport

__all__ = ["PackedAttestationStatementSupport"]


@final
class PackedAttestationStatementSupport(Fido2AttestationStatementSupport):
    """Verifies ``packed`` statements.

    A statement signed by the credential's own key (self attestation), or by a
    key the authenticator's make shares, certified in ``x5c`` (basic).
    """

    __slots__ = ()

    FORMAT: ClassVar[str] = "packed"

"""The ``apple`` attestation format: anonymous attestation from an Apple device."""

from __future__ import annotations

from typing import ClassVar, final

from ._fido2_attestation_statement_support import Fido2AttestationStatementSupport

__all__ = ["AppleAttestationStatementSupport"]


@final
class AppleAttestationStatementSupport(Fido2AttestationStatementSupport):
    """Verifies ``apple`` statements.

    A statement certified by Apple's anonymisation authority for the one
    credential. Accepted, and never trusted in this version.
    """

    __slots__ = ()

    FORMAT: ClassVar[str] = "apple"

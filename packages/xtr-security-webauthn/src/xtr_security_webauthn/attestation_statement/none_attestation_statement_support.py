"""The ``none`` attestation format: no statement at all."""

from __future__ import annotations

from typing import ClassVar, final

from ._fido2_attestation_statement_support import Fido2AttestationStatementSupport

__all__ = ["NoneAttestationStatementSupport"]


@final
class NoneAttestationStatementSupport(Fido2AttestationStatementSupport):
    """Verifies ``none`` statements.

    A registration whose authenticator, or browser, gave no statement: nothing is
    known of the authenticator, which is what most relying parties ask for.
    """

    __slots__ = ()

    FORMAT: ClassVar[str] = "none"

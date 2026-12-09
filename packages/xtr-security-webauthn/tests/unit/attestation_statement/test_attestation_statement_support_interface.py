"""What a verifier of one attestation format answers to."""

from __future__ import annotations

from xtr_security_webauthn.attestation_statement.attestation_statement_support_interface import (
    AttestationStatementSupportInterface,
)
from xtr_security_webauthn.attestation_statement.none_attestation_statement_support import (
    NoneAttestationStatementSupport,
)


def test_a_shipped_support_satisfies_it() -> None:
    assert isinstance(NoneAttestationStatementSupport(), AttestationStatementSupportInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), AttestationStatementSupportInterface)

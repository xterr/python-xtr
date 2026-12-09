"""What an attestation statement proved, once verified in its format."""

from __future__ import annotations

from xtr_security_webauthn.attestation_statement.attestation_statement import AttestationStatement
from xtr_security_webauthn.attestation_type import AttestationType


def test_it_holds_the_format_the_type_and_the_trust_path() -> None:
    statement = AttestationStatement(
        fmt="packed", attestation_type=AttestationType.BASIC, trust_path=(b"\x30",)
    )

    assert (statement.fmt, statement.attestation_type, statement.trust_path) == (
        "packed",
        AttestationType.BASIC,
        (b"\x30",),
    )

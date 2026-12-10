"""What an attestation statement proved, once verified in its format."""

from __future__ import annotations

from xtr_security_webauthn.attestation_statement.attestation_statement import AttestationStatement
from xtr_security_webauthn.attestation_type import AttestationType


def test_it_holds_the_format_the_type_the_trust_path_and_the_algorithm() -> None:
    statement = AttestationStatement(
        fmt="packed",
        attestation_type=AttestationType.BASIC,
        trust_path=(b"\x30",),
        algorithm=-7,
    )

    assert (
        statement.fmt,
        statement.attestation_type,
        statement.trust_path,
        statement.algorithm,
    ) == (
        "packed",
        AttestationType.BASIC,
        (b"\x30",),
        -7,
    )

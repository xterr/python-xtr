"""What a registration's attestation proved about the authenticator."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.attestation_type import AttestationType


@pytest.mark.parametrize(
    ("member", "value"),
    [
        (AttestationType.NONE, "none"),
        (AttestationType.SELF, "self"),
        (AttestationType.BASIC, "basic"),
        (AttestationType.ATTESTATION_CA, "attca"),
        (AttestationType.ANONYMIZATION_CA, "anonca"),
    ],
)
def test_each_member_is_written_as_webauthn_names_it(member: AttestationType, value: str) -> None:
    assert member.value == value
    assert AttestationType(value) is member


def test_it_has_no_other_member() -> None:
    assert len(AttestationType) == 5

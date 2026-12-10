"""A registration's attestation object, as the server reads it."""

from __future__ import annotations

from xtr_security_webauthn.attestation_object import AttestationObject
from xtr_security_webauthn.authenticator_data import AuthenticatorData


def test_it_holds_the_format_and_the_authenticator_data() -> None:
    data = AuthenticatorData(
        rp_id_hash=bytes(32),
        user_present=True,
        user_verified=True,
        backup_eligible=True,
        backup_state=True,
        sign_count=0,
    )

    attestation = AttestationObject(fmt="none", authenticator_data=data)

    assert attestation.fmt == "none"
    assert attestation.authenticator_data is data

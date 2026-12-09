"""The methods a passkey sign-in proved, from what the registration stored."""

from __future__ import annotations

from typing import TYPE_CHECKING

from xtr_security_core.authentication.authentication_method import AuthenticationMethod

from xtr_security_webauthn.attestation_type import AttestationType

if TYPE_CHECKING:
    from xtr_security_webauthn.model.credential_record_interface import CredentialRecordInterface

__all__ = ["proof_methods"]


def proof_methods(record: CredentialRecordInterface, *, user_verified: bool) -> tuple[str, ...]:
    """Return the authentication methods a sign-in with ``record``'s passkey proved.

    The possession comes first. A passkey that may be synced proves a software
    key (``swk``): its key can be copied. One bound to its device proves a
    hardware key (``hwk``) only when its registration's attestation was a
    basic one verified against a configured trust anchor — without that, a
    software authenticator could claim to be bound — and otherwise possession
    of a key, hardware or software left open (``pop``). The authority types
    prove no make in this version, whatever the record says of them.

    Every passkey sign-in tests the user's presence (``user``); one whose
    authenticator verified its user proves two factors (``mfa``).
    """
    if record.is_backup_eligible():
        possession = AuthenticationMethod.SOFTWARE_KEY
    elif record.get_attestation_type() is AttestationType.BASIC and record.is_attestation_trusted():
        possession = AuthenticationMethod.HARDWARE_KEY
    else:
        possession = AuthenticationMethod.PROOF_OF_POSSESSION
    methods = (possession, AuthenticationMethod.USER_PRESENCE)
    return (*methods, AuthenticationMethod.MULTIPLE_FACTORS) if user_verified else methods

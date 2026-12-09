"""What a ceremony step is handed: the response read, the options, the record, the configuration."""

from __future__ import annotations

import hashlib

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    RP_ID,
    USER_HANDLE,
    creation_context,
    record_of,
    request_context,
)
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.authenticator_assertion_response import AuthenticatorAssertionResponse
from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_a_registration_context_hands_out_the_attestation_alone() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    context = creation_context(document)

    assert context.is_registration
    assert context.rp_id == RP_ID
    assert isinstance(context.attestation_response(), AuthenticatorAttestationResponse)
    assert context.attestation_object is not None
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = context.assertion_response()
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = context.stored_record()


def test_a_sign_in_context_hands_out_the_assertion_and_the_record() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    record = record_of(credential)

    context = request_context(authenticator.get(credential, CHALLENGE), record)

    assert not context.is_registration
    assert context.rp_id == RP_ID
    assert isinstance(context.assertion_response(), AuthenticatorAssertionResponse)
    assert context.stored_record() is record
    assert context.attestation_object is None
    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = context.attestation_response()


def test_the_client_data_hash_is_taken_over_the_bytes_the_browser_sent() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    context = creation_context(document)

    raw = context.attestation_response().client_data_json
    assert context.client_data_hash() == hashlib.sha256(raw).digest()


def test_its_findings_start_empty() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    context = creation_context(document)

    assert context.attestation_type is None
    assert context.trust_path == ()
    assert not context.attestation_trusted
    assert context.discoverable is None

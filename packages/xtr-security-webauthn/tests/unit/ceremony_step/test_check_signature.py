"""The assertion's signature verifies against the stored key, over the bytes the browser sent."""

from __future__ import annotations

import hashlib
from typing import cast

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, record_of, request_context
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.ceremony_step.check_signature import CheckSignature
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


class _RecordingVerifier:
    def __init__(self, *, answer: bool) -> None:
        self.answer: bool = answer
        self.calls: list[tuple[bytes, bytes, bytes]] = []

    def verify(self, public_key: bytes, signed_data: bytes, signature: bytes) -> bool:
        self.calls.append((public_key, signed_data, signature))
        return self.answer


def _fake(verifier: _RecordingVerifier) -> AssertionSignatureVerifier:
    return cast("AssertionSignatureVerifier", cast("object", verifier))


def test_a_valid_signature_passes() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    context = request_context(authenticator.get(credential, CHALLENGE), record_of(credential))

    CheckSignature(AssertionSignatureVerifier()).process(context)


def test_a_signature_that_does_not_verify_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, signature=b"\x30\x02\x02\x00")

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckSignature(AssertionSignatureVerifier()).process(
            request_context(document, record_of(credential))
        )


def test_the_signed_data_is_the_raw_bytes_concatenated_however_the_json_reads() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    client_data_json = (
        b'{ "origin" : "https://testserver",\n'
        b' "challenge": "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8",'
        b' "type": "webauthn.get" }'
    )
    document = authenticator.get(credential, CHALLENGE, client_data_json=client_data_json)
    context = request_context(document, record_of(credential))
    verifier = _RecordingVerifier(answer=True)

    CheckSignature(_fake(verifier)).process(context)

    response = context.assertion_response()
    ((public_key, signed_data, signature),) = verifier.calls
    assert public_key == credential.public_key
    assert signed_data == response.authenticator_data + hashlib.sha256(client_data_json).digest()
    assert signature == response.signature
    CheckSignature(AssertionSignatureVerifier()).process(context)


def test_the_verifiers_false_refuses_the_ceremony() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    context = request_context(authenticator.get(credential, CHALLENGE), record_of(credential))

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckSignature(_fake(_RecordingVerifier(answer=False))).process(context)

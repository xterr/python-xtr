"""What the browser is asked to sign in with a passkey with."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.public_key_credential_request_options import (
    PublicKeyCredentialRequestOptions,
)
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

_CHALLENGE = bytes(range(32))


def test_the_least_it_holds_is_written_as_webauthn_json() -> None:
    options = PublicKeyCredentialRequestOptions(challenge=_CHALLENGE)

    assert options.to_json() == {
        "challenge": "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8",
        "allowCredentials": [],
        "userVerification": "preferred",
        "hints": [],
    }


def test_the_timeout_the_rp_id_and_the_hints_are_written() -> None:
    options = PublicKeyCredentialRequestOptions(
        challenge=_CHALLENGE,
        timeout=300000,
        rp_id="example.com",
        hints=(PublicKeyCredentialHint.CLIENT_DEVICE,),
    )

    written = options.to_json()

    assert written["timeout"] == 300000
    assert written["rpId"] == "example.com"
    assert written["hints"] == ["client-device"]


def test_every_member_it_holds_reads_back() -> None:
    options = PublicKeyCredentialRequestOptions(
        challenge=_CHALLENGE,
        timeout=300000,
        rp_id="example.com",
        allow_credentials=(
            PublicKeyCredentialDescriptor(
                id=bytes(20),
                transports=(AuthenticatorTransport.INTERNAL, AuthenticatorTransport.HYBRID),
            ),
        ),
        user_verification=UserVerificationRequirement.REQUIRED,
        hints=(PublicKeyCredentialHint.SECURITY_KEY,),
        extensions=AuthenticationExtensions({"appid": "https://example.com"}),
    )

    assert PublicKeyCredentialRequestOptions.from_json(options.to_json()) == options


def test_a_challenge_under_sixteen_bytes_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialRequestOptions(challenge=bytes(15))


def test_a_timeout_of_no_milliseconds_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialRequestOptions(challenge=_CHALLENGE, timeout=0)


def test_a_document_missing_its_challenge_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialRequestOptions.from_json({"userVerification": "preferred"})

"""What the browser is asked to make a new passkey with."""

from __future__ import annotations

from dataclasses import replace

import pytest

from xtr_security_webauthn.attestation_conveyance_preference import (
    AttestationConveyancePreference,
)
from xtr_security_webauthn.authentication_extensions import AuthenticationExtensions
from xtr_security_webauthn.authenticator_selection_criteria import AuthenticatorSelectionCriteria
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential_creation_options import (
    PublicKeyCredentialCreationOptions,
)
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor
from xtr_security_webauthn.public_key_credential_hint import PublicKeyCredentialHint
from xtr_security_webauthn.public_key_credential_parameters import PublicKeyCredentialParameters
from xtr_security_webauthn.public_key_credential_rp_entity import PublicKeyCredentialRpEntity
from xtr_security_webauthn.public_key_credential_user_entity import PublicKeyCredentialUserEntity
from xtr_security_webauthn.resident_key_requirement import ResidentKeyRequirement

_RP = PublicKeyCredentialRpEntity(id="example.com", name="Example")
_USER = PublicKeyCredentialUserEntity(id=b"\x01" * 32, name="alice", display_name="Alice")
_CHALLENGE = bytes(range(32))
_ALGORITHMS = (
    PublicKeyCredentialParameters(alg=-8),
    PublicKeyCredentialParameters(alg=-7),
    PublicKeyCredentialParameters(alg=-257),
)


_OPTIONS = PublicKeyCredentialCreationOptions(
    rp=_RP,
    user=_USER,
    challenge=_CHALLENGE,
    pub_key_cred_params=_ALGORITHMS,
)


def test_the_least_it_holds_is_written_as_webauthn_json() -> None:
    assert _OPTIONS.to_json() == {
        "rp": {"id": "example.com", "name": "Example"},
        "user": {
            "id": "AQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQEBAQE",
            "name": "alice",
            "displayName": "Alice",
        },
        "challenge": "AAECAwQFBgcICQoLDA0ODxAREhMUFRYXGBkaGxwdHh8",
        "pubKeyCredParams": [
            {"type": "public-key", "alg": -8},
            {"type": "public-key", "alg": -7},
            {"type": "public-key", "alg": -257},
        ],
        "excludeCredentials": [],
        "hints": [],
        "attestation": "none",
    }


def test_the_timeout_and_the_hints_are_written() -> None:
    options = replace(
        _OPTIONS,
        timeout=300000,
        hints=(PublicKeyCredentialHint.SECURITY_KEY, PublicKeyCredentialHint.HYBRID),
    )

    written = options.to_json()

    assert written["timeout"] == 300000
    assert written["hints"] == ["security-key", "hybrid"]


def test_every_member_it_holds_reads_back() -> None:
    options = replace(
        _OPTIONS,
        timeout=300000,
        exclude_credentials=(
            PublicKeyCredentialDescriptor(id=bytes(16), transports=(AuthenticatorTransport.USB,)),
        ),
        authenticator_selection=AuthenticatorSelectionCriteria(
            resident_key=ResidentKeyRequirement.REQUIRED,
        ),
        hints=(PublicKeyCredentialHint.CLIENT_DEVICE,),
        attestation=AttestationConveyancePreference.DIRECT,
        extensions=AuthenticationExtensions({"credProps": True}),
    )

    assert PublicKeyCredentialCreationOptions.from_json(options.to_json()) == options


def test_a_challenge_under_sixteen_bytes_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = replace(_OPTIONS, challenge=bytes(15))


def test_no_algorithm_at_all_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = replace(_OPTIONS, pub_key_cred_params=())


@pytest.mark.parametrize("timeout", [0, -1])
def test_a_timeout_that_is_no_positive_count_of_milliseconds_is_refused(timeout: int) -> None:
    with pytest.raises(InvalidDataError):
        _ = replace(_OPTIONS, timeout=timeout)


def test_a_document_missing_its_user_is_refused() -> None:
    document = _OPTIONS.to_json()
    del document["user"]

    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialCreationOptions.from_json(document)


def test_a_document_asking_an_unknown_attestation_is_refused() -> None:
    document = _OPTIONS.to_json()
    document["attestation"] = "everything"

    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialCreationOptions.from_json(document)

"""What an authenticator answered a registration with, as the browser sent it."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.authenticator_attestation_response import (
    AuthenticatorAttestationResponse,
)
from xtr_security_webauthn.authenticator_transport import AuthenticatorTransport
from xtr_security_webauthn.exception import InvalidDataError


def test_it_reads_every_member_it_keeps() -> None:
    response = AuthenticatorAttestationResponse.from_json(
        {
            "clientDataJSON": "eyJ9",
            "attestationObject": "oWM",
            "transports": ["hybrid", "internal"],
            "publicKeyAlgorithm": -7,
        }
    )

    assert response == AuthenticatorAttestationResponse(
        client_data_json=b'{"}',
        attestation_object=b"\xa1c",
        transports=(AuthenticatorTransport.HYBRID, AuthenticatorTransport.INTERNAL),
        public_key_algorithm=-7,
    )


def test_the_transports_and_algorithm_are_optional() -> None:
    response = AuthenticatorAttestationResponse.from_json(
        {"clientDataJSON": "eyJ9", "attestationObject": "oWM"}
    )

    assert response.transports == ()
    assert response.public_key_algorithm is None


def test_a_transport_it_does_not_know_is_left_out() -> None:
    response = AuthenticatorAttestationResponse.from_json(
        {"clientDataJSON": "eyJ9", "attestationObject": "oWM", "transports": ["usb", "warp"]}
    )

    assert response.transports == (AuthenticatorTransport.USB,)


def test_a_response_without_its_attestation_object_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = AuthenticatorAttestationResponse.from_json({"clientDataJSON": "eyJ9"})


def test_an_algorithm_that_is_no_integer_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = AuthenticatorAttestationResponse.from_json(
            {"clientDataJSON": "eyJ9", "attestationObject": "oWM", "publicKeyAlgorithm": "-7"}
        )

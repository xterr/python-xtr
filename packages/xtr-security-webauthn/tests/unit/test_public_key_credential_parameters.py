"""A signature algorithm the server accepts a new credential's key in."""

from __future__ import annotations

import pytest

from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential_parameters import PublicKeyCredentialParameters


def test_it_is_written_as_webauthn_json() -> None:
    assert PublicKeyCredentialParameters(alg=-7).to_json() == {"type": "public-key", "alg": -7}


def test_what_it_writes_reads_back() -> None:
    parameters = PublicKeyCredentialParameters(alg=-257)

    assert PublicKeyCredentialParameters.from_json(parameters.to_json()) == parameters


def test_a_document_of_another_type_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialParameters.from_json({"type": "password", "alg": -7})


def test_a_document_whose_algorithm_is_no_integer_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialParameters.from_json({"type": "public-key", "alg": "ES256"})

"""A credential read from the body a browser posted, no larger than one can be."""

from __future__ import annotations

import json

import pytest

from xtr_security_webauthn.exception import InvalidDataError
from xtr_security_webauthn.public_key_credential import PublicKeyCredential
from xtr_security_webauthn.public_key_credential_loader import (
    MAX_CREDENTIAL_DEPTH,
    MAX_CREDENTIAL_SIZE,
    PublicKeyCredentialLoader,
)

_DOCUMENT: dict[str, object] = {
    "id": "AQID",
    "rawId": "AQID",
    "type": "public-key",
    "response": {"clientDataJSON": "eyJ9", "authenticatorData": "AAEC", "signature": "MEU"},
}


def test_it_reads_the_credential_a_body_holds() -> None:
    credential = PublicKeyCredentialLoader().load(json.dumps(_DOCUMENT).encode())

    assert credential == PublicKeyCredential.from_json(_DOCUMENT)


def test_the_cap_is_sixty_four_kibibytes() -> None:
    assert MAX_CREDENTIAL_SIZE == 65536


def test_a_body_at_the_cap_is_read() -> None:
    body = json.dumps(_DOCUMENT).encode()
    padded = body[:-1] + b" " * (MAX_CREDENTIAL_SIZE - len(body)) + b"}"

    assert PublicKeyCredentialLoader().load(padded).id == "AQID"


def test_a_body_over_the_cap_is_refused_before_it_is_read() -> None:
    body = json.dumps(_DOCUMENT).encode()
    padded = body[:-1] + b" " * (MAX_CREDENTIAL_SIZE - len(body) + 1) + b"}"

    with pytest.raises(InvalidDataError, match="65536"):
        _ = PublicKeyCredentialLoader().load(padded)


@pytest.mark.parametrize("body", [b"", b"{", b"\xff\xfe\x00", b"[" * 30000 + b"]" * 30000])
def test_a_body_that_is_no_json_is_refused(body: bytes) -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialLoader().load(body)


def test_json_that_is_no_credential_is_refused() -> None:
    with pytest.raises(InvalidDataError):
        _ = PublicKeyCredentialLoader().load(b"[]")


def _nested(levels: int) -> object:
    value: object = []
    for _ in range(levels - 1):
        value = [value]
    return value


def _with_extension_results_nested(levels: int) -> bytes:
    """Return a credential whose depth, the credential and its results counted, is ``levels``."""
    document = {**_DOCUMENT, "clientExtensionResults": {"deep": _nested(levels - 2)}}
    return json.dumps(document).encode()


def test_the_depth_cap_is_thirty_two_levels() -> None:
    assert MAX_CREDENTIAL_DEPTH == 32


def test_a_credential_nested_thirty_two_levels_deep_is_read() -> None:
    credential = PublicKeyCredentialLoader().load(_with_extension_results_nested(32))

    assert credential.id == "AQID"


def test_a_credential_nested_deeper_than_thirty_two_levels_is_refused() -> None:
    with pytest.raises(InvalidDataError, match="32"):
        _ = PublicKeyCredentialLoader().load(_with_extension_results_nested(33))

from __future__ import annotations

import pytest
from xtr_http_client_contracts import MultipartFile

from xtr_gotenberg.exception import InvalidBuilderConfigurationError
from xtr_gotenberg.stage import SignStage

_PKCS12 = MultipartFile(b"\x30\x82", "signer.p12")
_CERTIFICATE = MultipartFile(b"-----BEGIN CERTIFICATE-----", "cert.pem")
_KEY = MultipartFile(b"-----BEGIN PRIVATE KEY-----", "key.pem")
_PLANTED = "planted-secret"
"""A password planted where nothing but Gotenberg may read it."""


def test_a_pkcs12_file_alone_is_named_and_read() -> None:
    stage = SignStage(_PKCS12)

    assert stage.to_json() == {"op": "sign", "certificate": "signer.p12"}
    assert stage.files() == (_PKCS12,)


def test_a_pem_certificate_and_its_key_are_both_named_and_read() -> None:
    stage = SignStage(_CERTIFICATE, key=_KEY)

    assert stage.to_json() == {"op": "sign", "certificate": "cert.pem", "key": "key.pem"}
    assert stage.files() == (_CERTIFICATE, _KEY)


def test_every_option_is_sent_under_its_name_as_native_json() -> None:
    stage = SignStage(
        _PKCS12,
        certificate_password=_PLANTED,
        reason="Approval",
        location="Paris",
        contact_info="ada@example.com",
        name="Ada",
        pades=True,
        timestamp_url="http://tsa.example.com",
    )

    assert stage.to_json() == {
        "op": "sign",
        "certificate": "signer.p12",
        "certificatePassword": _PLANTED,
        "reason": "Approval",
        "location": "Paris",
        "contactInfo": "ada@example.com",
        "name": "Ada",
        "pades": True,
        "timestampUrl": "http://tsa.example.com",
    }


def test_a_timestamp_authority_that_is_not_an_http_url_is_refused() -> None:
    with pytest.raises(InvalidBuilderConfigurationError, match="timestamp_url"):
        _ = SignStage(_PKCS12, timestamp_url="tsa.example.com")


def test_the_certificate_password_stays_out_of_its_repr() -> None:
    assert _PLANTED not in repr(SignStage(_PKCS12, certificate_password=_PLANTED))

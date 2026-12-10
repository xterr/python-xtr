"""The chain helpers: certificates issued as asked, and the ones no builder makes."""

from __future__ import annotations

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.asymmetric import padding, rsa

from tests.support.chains import (
    PLACEHOLDER,
    issue,
    key_usage,
    renamed_extension,
    root,
    signed_with_sha1,
)


def _read(der: bytes) -> x509.Certificate:
    return x509.load_der_x509_certificate(der)


def _constraints(der: bytes) -> x509.BasicConstraints:
    return _read(der).extensions.get_extension_for_class(x509.BasicConstraints).value


def test_a_root_is_a_self_signed_authority() -> None:
    authority = root("Root", path_length=2)

    certificate = _read(authority.der)

    certificate.verify_directly_issued_by(certificate)
    assert _constraints(authority.der).ca
    assert _constraints(authority.der).path_length == 2


def test_a_root_carries_the_key_usage_it_is_given() -> None:
    authority = root("Root", key_usage=key_usage(cert_sign=False))

    usage = _read(authority.der).extensions.get_extension_for_class(x509.KeyUsage).value

    assert not usage.key_cert_sign
    assert usage.digital_signature


def test_a_certificate_issued_is_signed_by_its_issuer_under_its_name() -> None:
    authority = root("Root")

    issued = issue(authority, "Intermediate", ca=True, path_length=0)

    _read(issued.der).verify_directly_issued_by(_read(authority.der))
    assert _constraints(issued.der).path_length == 0


def test_a_certificate_issued_as_no_authority_says_so_or_says_nothing() -> None:
    authority = root("Root")

    assert not _constraints(issue(authority, "Leaf").der).ca
    with pytest.raises(x509.ExtensionNotFound):
        _ = _constraints(issue(authority, "Bare", ca=None).der)


def test_a_certificate_issued_carries_its_key_and_extensions() -> None:
    authority = root("Root")
    key = rsa.generate_private_key(65537, 2048)
    extra = x509.UnrecognizedExtension(x509.ObjectIdentifier("1.2.3.4.5"), b"\x05\x00")

    issued = issue(authority, "Leaf", key=key, extensions=((extra, True),))

    certificate = _read(issued.der)
    assert certificate.public_key() == key.public_key()
    extension = certificate.extensions.get_extension_for_oid(extra.oid)
    assert extension.critical


def test_a_renamed_extension_appears_under_its_new_name_still_signed() -> None:
    authority = root("Root")
    placeholder = x509.UnrecognizedExtension(PLACEHOLDER, b"\x30\x03\x01\x01\xff")
    issued = issue(authority, "Twice", ca=True, extensions=((placeholder, True),))

    renamed = renamed_extension(issued.der, authority, x509.OID_BASIC_CONSTRAINTS)

    _read(renamed).verify_directly_issued_by(_read(authority.der))
    with pytest.raises(x509.DuplicateExtension):
        _ = _read(renamed).extensions


def test_a_certificate_resigned_with_sha1_is_signed_so() -> None:
    authority = root("Root", key=rsa.generate_private_key(65537, 2048))
    issued = issue(authority, "Leaf")

    weak = _read(signed_with_sha1(issued.der, authority))

    assert isinstance(weak.signature_hash_algorithm, hashes.SHA1)
    public_key = _read(authority.der).public_key()
    assert isinstance(public_key, rsa.RSAPublicKey)
    public_key.verify(
        weak.signature,
        weak.tbs_certificate_bytes,
        padding.PKCS1v15(),
        hashes.SHA1(),  # noqa: S303 -- the weak hash is what is checked
    )

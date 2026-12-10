"""The test certificate authority mints a root and attestation certificates under it."""

from __future__ import annotations

import datetime

from cryptography import x509
from cryptography.x509.oid import NameOID

from tests.support.certificates import AAGUID_EXTENSION, CertificateAuthority


def test_its_root_is_a_self_signed_ca_certificate() -> None:
    authority = CertificateAuthority.mint()

    root = x509.load_der_x509_certificate(authority.root)

    assert root.issuer == root.subject
    assert root.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    root.verify_directly_issued_by(root)


def test_an_attestation_certificate_meets_the_packed_requirements() -> None:
    authority = CertificateAuthority.mint()
    aaguid = bytes(range(16))

    certificate, _ = authority.attestation_certificate(aaguid=aaguid)

    leaf = x509.load_der_x509_certificate(certificate)
    leaf.verify_directly_issued_by(x509.load_der_x509_certificate(authority.root))
    assert leaf.version is x509.Version.v3
    unit = leaf.subject.get_attributes_for_oid(NameOID.ORGANIZATIONAL_UNIT_NAME)
    assert unit[0].value == "Authenticator Attestation"
    assert not leaf.extensions.get_extension_for_class(x509.BasicConstraints).value.ca
    extension = leaf.extensions.get_extension_for_oid(AAGUID_EXTENSION)
    assert not extension.critical
    assert isinstance(extension.value, x509.UnrecognizedExtension)
    assert extension.value.value == b"\x04\x10" + aaguid


def test_its_certificates_are_valid_over_a_fixed_window() -> None:
    authority = CertificateAuthority.mint()
    certificate, _ = authority.attestation_certificate()

    leaf = x509.load_der_x509_certificate(certificate)

    assert leaf.not_valid_before_utc == datetime.datetime(2020, 1, 1, tzinfo=datetime.UTC)
    assert leaf.not_valid_after_utc == datetime.datetime(2050, 1, 1, tzinfo=datetime.UTC)


def test_two_authorities_mint_two_roots() -> None:
    assert CertificateAuthority.mint().root != CertificateAuthority.mint().root

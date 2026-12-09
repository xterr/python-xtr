"""An attestation's certificates weighed against the roots an application trusts."""

from __future__ import annotations

import datetime

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization

from tests.fixtures.attestation_anchors import MICROSOFT_TPM_ROOT, YUBICO_U2F_ROOT
from tests.fixtures.attestation_vectors import TPM
from tests.support.certificates import CertificateAuthority
from xtr_security_webauthn import _fido2
from xtr_security_webauthn.ceremony_step._trust_path import chains_to_anchor

_NOW = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)


def _tpm_path() -> tuple[bytes, ...]:
    _, trust_path = _fido2.verify_attestation(TPM.attestation_object(), TPM.client_data_hash)
    return trust_path


def test_a_certificate_issued_by_a_configured_root_chains_to_it() -> None:
    authority = CertificateAuthority.mint()
    certificate, _ = authority.attestation_certificate()

    assert chains_to_anchor((certificate,), (authority.root,), _NOW)


def test_a_certificate_issued_by_another_root_does_not() -> None:
    certificate, _ = CertificateAuthority.mint().attestation_certificate()

    assert not chains_to_anchor((certificate,), (CertificateAuthority.mint().root,), _NOW)


def test_nothing_chains_without_a_root_or_without_certificates() -> None:
    authority = CertificateAuthority.mint()
    certificate, _ = authority.attestation_certificate()

    assert not chains_to_anchor((certificate,), (), _NOW)
    assert not chains_to_anchor((), (authority.root,), _NOW)


def test_a_chain_through_an_intermediate_reaches_its_root() -> None:
    assert chains_to_anchor(_tpm_path(), (MICROSOFT_TPM_ROOT,), _NOW)


def test_an_intermediate_configured_as_the_anchor_is_trusted_itself() -> None:
    intermediate = _tpm_path()[1]

    assert chains_to_anchor(_tpm_path(), (intermediate,), _NOW)


def test_a_chain_whose_links_do_not_follow_does_not_chain() -> None:
    leaf, _ = _tpm_path()
    unrelated, _ = CertificateAuthority.mint().attestation_certificate()

    assert not chains_to_anchor((leaf, unrelated), (MICROSOFT_TPM_ROOT,), _NOW)


def test_a_chain_out_of_its_validity_does_not_chain() -> None:
    authority = CertificateAuthority.mint()
    certificate, _ = authority.attestation_certificate()
    later = datetime.datetime(2051, 1, 1, tzinfo=datetime.UTC)

    assert not chains_to_anchor((certificate,), (authority.root,), later)
    assert not chains_to_anchor(_tpm_path(), (MICROSOFT_TPM_ROOT,), later)


def test_an_issuer_in_the_path_that_is_no_authority_breaks_the_chain() -> None:
    authority = CertificateAuthority.mint()
    issuer, issuer_key = authority.attestation_certificate()
    leaf = (
        x509.CertificateBuilder()
        .subject_name(x509.Name([x509.NameAttribute(x509.NameOID.COMMON_NAME, "Leaf")]))
        .issuer_name(x509.load_der_x509_certificate(issuer).subject)
        .public_key(issuer_key.public_key())
        .serial_number(1)
        .not_valid_before(datetime.datetime(2020, 1, 1, tzinfo=datetime.UTC))
        .not_valid_after(datetime.datetime(2050, 1, 1, tzinfo=datetime.UTC))
        .sign(issuer_key, hashes.SHA256())
    )

    leaf_der = leaf.public_bytes(serialization.Encoding.DER)

    assert not chains_to_anchor((leaf_der, issuer), (authority.root,), _NOW)


def test_bytes_that_are_no_certificate_do_not_chain() -> None:
    assert not chains_to_anchor((b"\x30\x00",), (YUBICO_U2F_ROOT,), _NOW)
    assert not chains_to_anchor(_tpm_path(), (b"\x30\x00",), _NOW)

"""An attestation's certificates weighed against the roots an application trusts."""

from __future__ import annotations

import datetime

import pytest
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa

from tests.fixtures.attestation_anchors import MICROSOFT_TPM_ROOT, YUBICO_U2F_ROOT
from tests.fixtures.attestation_vectors import TPM
from tests.support.certificates import CertificateAuthority
from tests.support.chains import (
    PLACEHOLDER,
    Issued,
    issue,
    key_usage,
    renamed_extension,
    root,
    signed_with_sha1,
)
from xtr_security_webauthn import _fido2
from xtr_security_webauthn.ceremony_step._trust_path import (
    chains_to_anchor,
    read_trust_anchors,
    signed_over_sha1,
)
from xtr_security_webauthn.exception import InvalidConfigurationError

_NOW = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)
_UNKNOWN: x509.ObjectIdentifier = x509.ObjectIdentifier("1.2.3.4.5")


def _tpm_path() -> tuple[bytes, ...]:
    _, trust_path, _ = _fido2.verify_attestation(TPM.attestation_object(), TPM.client_data_hash)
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


def _rsa(size: int) -> rsa.RSAPrivateKey:
    return rsa.generate_private_key(65537, size)


def _chain(anchor: Issued, intermediates: int) -> tuple[bytes, ...]:
    """Return a path of a leaf under ``intermediates`` authorities under ``anchor``, leaf first."""
    issuer = anchor
    above: list[bytes] = []
    for index in range(intermediates):
        issuer = issue(issuer, f"Intermediate {index}", ca=True)
        above.insert(0, issuer.der)
    return (issue(issuer, "Leaf").der, *above)


def _renamed_under(
    anchor: Issued, placeholder_value: bytes, *, ca: bool | None
) -> tuple[bytes, ...]:
    """Return a leaf under an intermediate whose placeholder extension is basic constraints."""
    placeholder = x509.UnrecognizedExtension(PLACEHOLDER, placeholder_value)
    intermediate = issue(anchor, "Intermediate", ca=ca, extensions=((placeholder, True),))
    renamed = renamed_extension(intermediate.der, anchor, x509.OID_BASIC_CONSTRAINTS)
    return (issue(intermediate, "Leaf").der, renamed)


def test_an_intermediate_carrying_one_extension_twice_is_untrusted_not_an_error() -> None:
    anchor = root("Root")
    path = _renamed_under(anchor, b"\x30\x03\x01\x01\xff", ca=True)

    assert not chains_to_anchor(path, (anchor.der,), _NOW)


def test_an_intermediate_with_an_extension_that_does_not_read_is_untrusted_not_an_error() -> None:
    anchor = root("Root")
    path = _renamed_under(anchor, b"\x02\x01\x00", ca=None)

    assert not chains_to_anchor(path, (anchor.der,), _NOW)


def test_a_path_of_five_certificates_is_trusted() -> None:
    anchor = root("Root")

    assert chains_to_anchor(_chain(anchor, 4), (anchor.der,), _NOW)


def test_a_path_longer_than_five_certificates_is_not() -> None:
    anchor = root("Root")

    assert not chains_to_anchor(_chain(anchor, 5), (anchor.der,), _NOW)


def test_an_issuer_whose_key_usage_allows_certificates_issues_them() -> None:
    anchor = root("Root")
    intermediate = issue(anchor, "Intermediate", ca=True, key_usage=key_usage(cert_sign=True))

    path = (issue(intermediate, "Leaf").der, intermediate.der)

    assert chains_to_anchor(path, (anchor.der,), _NOW)


def test_an_issuer_whose_key_usage_leaves_certificates_out_issues_none() -> None:
    anchor = root("Root")
    intermediate = issue(anchor, "Intermediate", ca=True, key_usage=key_usage(cert_sign=False))

    path = (issue(intermediate, "Leaf").der, intermediate.der)

    assert not chains_to_anchor(path, (anchor.der,), _NOW)


def test_an_anchor_whose_key_usage_leaves_certificates_out_issues_none() -> None:
    anchor = root("Root", key_usage=key_usage(cert_sign=False))

    assert not chains_to_anchor(_chain(anchor, 0), (anchor.der,), _NOW)


def test_an_intermediate_allowing_no_authority_below_it_issues_none() -> None:
    anchor = root("Root")
    upper = issue(anchor, "Upper", ca=True, path_length=0)
    lower = issue(upper, "Lower", ca=True)

    path = (issue(lower, "Leaf").der, lower.der, upper.der)

    assert not chains_to_anchor(path, (anchor.der,), _NOW)


def test_an_anchor_allowing_fewer_authorities_than_stand_below_it_issues_none() -> None:
    strict = root("Root", path_length=0)
    loose = root("Root", path_length=1)

    assert not chains_to_anchor(_chain(strict, 1), (strict.der,), _NOW)
    assert chains_to_anchor(_chain(loose, 1), (loose.der,), _NOW)


@pytest.mark.parametrize("position", [0, 1], ids=["leaf", "intermediate"])
def test_an_extension_marked_critical_that_is_not_understood_breaks_the_chain(
    position: int,
) -> None:
    anchor = root("Root")
    unknown = ((x509.UnrecognizedExtension(_UNKNOWN, b"\x05\x00"), True),)
    intermediate = issue(anchor, "Intermediate", ca=True, extensions=unknown if position else ())
    leaf = issue(intermediate, "Leaf", extensions=() if position else unknown)

    assert not chains_to_anchor((leaf.der, intermediate.der), (anchor.der,), _NOW)


def test_an_extension_not_understood_but_not_critical_is_passed_over() -> None:
    anchor = root("Root")
    unknown = ((x509.UnrecognizedExtension(_UNKNOWN, b"\x05\x00"), False),)

    leaf = issue(anchor, "Leaf", extensions=unknown)

    assert chains_to_anchor((leaf.der,), (anchor.der,), _NOW)


def test_a_certificate_signed_over_sha1_is_told_apart() -> None:
    anchor = root("Root", key=_rsa(2048))
    leaf = issue(anchor, "Leaf")

    weak = x509.load_der_x509_certificate(signed_with_sha1(leaf.der, anchor))

    assert signed_over_sha1(weak)
    assert not signed_over_sha1(x509.load_der_x509_certificate(leaf.der))


def test_a_certificate_signed_over_sha1_does_not_chain() -> None:
    anchor = root("Root", key=_rsa(2048))
    leaf = signed_with_sha1(issue(anchor, "Leaf").der, anchor)

    assert not chains_to_anchor((leaf,), (anchor.der,), _NOW)


def test_an_anchor_holding_an_rsa_key_under_2048_bits_issues_nothing() -> None:
    anchor = root("Root", key=_rsa(1024))

    assert not chains_to_anchor(_chain(anchor, 0), (anchor.der,), _NOW)


@pytest.mark.parametrize("position", [0, 1], ids=["leaf", "intermediate"])
def test_a_certificate_of_an_rsa_key_under_2048_bits_breaks_the_chain(position: int) -> None:
    anchor = root("Root")
    intermediate = issue(anchor, "Intermediate", ca=True, key=_rsa(1024) if position else None)
    leaf = issue(intermediate, "Leaf", key=None if position else _rsa(1024))

    assert not chains_to_anchor((leaf.der, intermediate.der), (anchor.der,), _NOW)


def test_rsa_keys_of_2048_bits_chain() -> None:
    anchor = root("Root", key=_rsa(2048))
    leaf = issue(anchor, "Leaf", key=_rsa(2048))

    assert chains_to_anchor((leaf.der,), (anchor.der,), _NOW)


def test_trust_anchors_that_read_are_kept_in_order() -> None:
    first, second = root("First").der, root("Second").der

    assert read_trust_anchors([first, second]) == (first, second)


def test_a_trust_anchor_that_does_not_read_is_refused_naming_the_setting() -> None:
    with pytest.raises(InvalidConfigurationError, match=r'"trust_anchors"\[1\]'):
        _ = read_trust_anchors((root("Root").der, b"\x30\x00"))


def test_a_trust_anchor_with_an_extension_that_does_not_read_is_refused() -> None:
    anchor = root("Root")
    (_, renamed) = _renamed_under(anchor, b"\x02\x01\x00", ca=None)

    with pytest.raises(InvalidConfigurationError, match="trust_anchors"):
        _ = read_trust_anchors((renamed,))

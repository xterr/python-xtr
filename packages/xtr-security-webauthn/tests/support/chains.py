"""Certificate chains for the trust tests: issued as asked, and the ones no builder makes.

A trust path is weighed by rules a builder already keeps — one extension of each
kind, every extension well formed, no SHA-1 signature — so the certificates
breaking them are made by rewriting what a builder made, and signed again.
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import TYPE_CHECKING, Final

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec, padding, rsa
from cryptography.x509.oid import NameOID

from tests.support.certificates import NOT_AFTER, NOT_BEFORE

if TYPE_CHECKING:
    from collections.abc import Sequence

__all__ = [
    "PLACEHOLDER",
    "Issued",
    "issue",
    "key_usage",
    "renamed_extension",
    "root",
    "signed_with_sha1",
]

type PrivateKey = ec.EllipticCurvePrivateKey | rsa.RSAPrivateKey

PLACEHOLDER: Final = x509.ObjectIdentifier("1.2.3.4")
"""The name an extension is built under before :func:`renamed_extension` renames it."""

_ECDSA_SHA256: Final = bytes.fromhex("300a06082a8648ce3d040302")
_RSA_SHA256: Final = bytes.fromhex("300d06092a864886f70d01010b0500")
_RSA_SHA1: Final = bytes.fromhex("300d06092a864886f70d0101050500")


@dataclass(frozen=True, slots=True)
class Issued:
    """A certificate and the key it certifies.

    Attributes:
        der: The certificate, DER.
        key: The private key of the public key it certifies.
    """

    der: bytes
    key: PrivateKey

    @property
    def subject(self) -> x509.Name:
        """The name the certificate gives its holder."""
        return x509.load_der_x509_certificate(self.der).subject


def key_usage(*, cert_sign: bool) -> x509.KeyUsage:
    """Return a key usage for signatures, and for certificates when ``cert_sign``."""
    return x509.KeyUsage(
        digital_signature=True,
        content_commitment=False,
        key_encipherment=False,
        data_encipherment=False,
        key_agreement=False,
        key_cert_sign=cert_sign,
        crl_sign=cert_sign,
        encipher_only=False,
        decipher_only=False,
    )


def root(
    name: str,
    *,
    key: PrivateKey | None = None,
    path_length: int | None = None,
    key_usage: x509.KeyUsage | None = None,
) -> Issued:
    """Return a self-signed authority named ``name``: a trust anchor a test configures."""
    signing_key = key if key is not None else ec.generate_private_key(ec.SECP256R1())
    subject = _name(name)
    builder = _builder(subject, subject, signing_key).add_extension(
        x509.BasicConstraints(ca=True, path_length=path_length), critical=True
    )
    if key_usage is not None:
        builder = builder.add_extension(key_usage, critical=True)
    return Issued(_signed(builder, signing_key), signing_key)


def issue(
    issuer: Issued,
    name: str,
    *,
    ca: bool | None = False,
    path_length: int | None = None,
    key: PrivateKey | None = None,
    key_usage: x509.KeyUsage | None = None,
    extensions: Sequence[tuple[x509.ExtensionType, bool]] = (),
) -> Issued:
    """Return a certificate named ``name`` issued by ``issuer``.

    Args:
        issuer: The authority signing it.
        name: Its subject's common name.
        ca: Whether it is an authority; ``None`` leaves its basic
            constraints out.
        path_length: How many authorities may stand below it.
        key: The key it certifies; a new P-256 one when not given.
        key_usage: The key usage it carries, if any.
        extensions: Further extensions, each with its criticality.
    """
    subject_key = key if key is not None else ec.generate_private_key(ec.SECP256R1())
    builder = _builder(_name(name), issuer.subject, subject_key)
    if ca is not None:
        builder = builder.add_extension(
            x509.BasicConstraints(ca=ca, path_length=path_length if ca else None), critical=True
        )
    if key_usage is not None:
        builder = builder.add_extension(key_usage, critical=True)
    for extension, critical in extensions:
        builder = builder.add_extension(extension, critical=critical)
    return Issued(_signed(builder, issuer.key), subject_key)


def renamed_extension(certificate: bytes, issuer: Issued, oid: x509.ObjectIdentifier) -> bytes:
    """Return ``certificate`` with its extension named :data:`PLACEHOLDER` named ``oid``.

    Signed again by ``issuer``, so only the extension is wrong: a second
    extension of a kind the certificate carries already, or one whose value
    does not read as its kind.
    """
    old, new = _oid_der(PLACEHOLDER), _oid_der(oid)
    assert len(old) == len(new), "the two names must encode to as many bytes"
    tbs = x509.load_der_x509_certificate(certificate).tbs_certificate_bytes
    assert tbs.count(old) == 1, "the placeholder must appear once"
    return _assembled(tbs.replace(old, new), issuer.key)


def signed_with_sha1(certificate: bytes, issuer: Issued) -> bytes:
    """Return ``certificate`` signed again by ``issuer``, an RSA authority, over SHA-1."""
    assert isinstance(issuer.key, rsa.RSAPrivateKey), "SHA-1 is rewritten for RSA only"
    tbs = x509.load_der_x509_certificate(certificate).tbs_certificate_bytes
    assert tbs.count(_RSA_SHA256) == 1, "the issuer signed it with SHA-256"
    weak = tbs.replace(_RSA_SHA256, _RSA_SHA1)
    signature = issuer.key.sign(weak, padding.PKCS1v15(), hashes.SHA1())  # noqa: S303 -- the weak hash is what is tested
    return _der(0x30, weak + _RSA_SHA1 + _der(0x03, b"\x00" + signature))


def _name(common_name: str) -> x509.Name:
    return x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, common_name)])


def _builder(
    subject: x509.Name, issuer: x509.Name, subject_key: PrivateKey
) -> x509.CertificateBuilder:
    # A fixed serial: a random one could hold the bytes a rewrite looks for.
    return (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(subject_key.public_key())
        .serial_number(1)
        .not_valid_before(NOT_BEFORE)
        .not_valid_after(NOT_AFTER)
    )


def _signed(builder: x509.CertificateBuilder, key: PrivateKey) -> bytes:
    return builder.sign(key, hashes.SHA256()).public_bytes(serialization.Encoding.DER)


def _assembled(tbs: bytes, key: PrivateKey) -> bytes:
    """Return the certificate of ``tbs``, signed by ``key`` over SHA-256."""
    if isinstance(key, rsa.RSAPrivateKey):
        signature = key.sign(tbs, padding.PKCS1v15(), hashes.SHA256())
        algorithm = _RSA_SHA256
    else:
        signature = key.sign(tbs, ec.ECDSA(hashes.SHA256()))
        algorithm = _ECDSA_SHA256
    return _der(0x30, tbs + algorithm + _der(0x03, b"\x00" + signature))


def _oid_der(oid: x509.ObjectIdentifier) -> bytes:
    """Return ``oid`` as DER writes it."""
    return _der(0x06, _oid_content(oid.dotted_string))


def _oid_content(dotted: str) -> bytes:
    """Return the content DER writes the object identifier ``dotted`` as, base 128 per arc."""
    first, second, *rest = (int(part) for part in dotted.split("."))
    content = bytearray([first * 40 + second])
    for arc in rest:
        chunk = [arc & 0x7F]
        remaining = arc >> 7
        while remaining:
            chunk.append(0x80 | (remaining & 0x7F))
            remaining >>= 7
        content.extend(reversed(chunk))
    return bytes(content)


def _der(tag: int, content: bytes) -> bytes:
    length = len(content)
    if length < 0x80:
        return bytes([tag, length]) + content
    size = length.to_bytes((length.bit_length() + 7) // 8, "big")
    return bytes([tag, 0x80 | len(size)]) + size + content

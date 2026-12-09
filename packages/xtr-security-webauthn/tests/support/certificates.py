"""A certificate authority for tests: a root to trust, and attestation certificates under it.

A registration's basic attestation is signed by a key its authenticator's make
shares, certified under the make's root; a relying party trusts it once that
root is configured as a trust anchor. Tests mint such a root and certificates
under it, so the trusted case is checked without a real authenticator.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass
from typing import Final, Self

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import ec
from cryptography.x509.oid import NameOID

__all__ = ["AAGUID_EXTENSION", "NOT_AFTER", "NOT_BEFORE", "CertificateAuthority"]

AAGUID_EXTENSION: Final = x509.ObjectIdentifier("1.3.6.1.4.1.45724.1.1.4")
"""The extension a FIDO attestation certificate names its authenticator's model in."""

NOT_BEFORE: Final = datetime.datetime(2020, 1, 1, tzinfo=datetime.UTC)
"""When every minted certificate starts being valid."""

NOT_AFTER: Final = datetime.datetime(2050, 1, 1, tzinfo=datetime.UTC)
"""When every minted certificate stops being valid."""


@dataclass(frozen=True, slots=True)
class CertificateAuthority:
    """A root certificate and its key, which certifies attestation keys.

    Attributes:
        root: The root certificate, DER: the trust anchor a test configures.
        key: The root's private key.
    """

    root: bytes
    key: ec.EllipticCurvePrivateKey

    @classmethod
    def mint(cls, name: str = "Test Attestation Root") -> Self:
        """Return a new authority whose self-signed root is named ``name``."""
        key = ec.generate_private_key(ec.SECP256R1())
        subject = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, name)])
        root = (
            _valid(x509.CertificateBuilder())
            .subject_name(subject)
            .issuer_name(subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .add_extension(x509.BasicConstraints(ca=True, path_length=None), critical=True)
            .sign(key, hashes.SHA256())
        )
        return cls(root=root.public_bytes(serialization.Encoding.DER), key=key)

    def attestation_certificate(
        self, *, aaguid: bytes | None = None
    ) -> tuple[bytes, ec.EllipticCurvePrivateKey]:
        """Return a new attestation certificate, DER, and the key it certifies.

        The certificate meets what a packed statement asks of one: version 3,
        a subject naming a country, an organisation, the unit
        ``Authenticator Attestation`` and a common name, no CA rights, and the
        authenticator's model when ``aaguid`` is given.
        """
        key = ec.generate_private_key(ec.SECP256R1())
        root = x509.load_der_x509_certificate(self.root)
        builder = (
            _valid(x509.CertificateBuilder())
            .subject_name(
                x509.Name(
                    [
                        x509.NameAttribute(NameOID.COUNTRY_NAME, "SE"),
                        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "Test Authenticators"),
                        x509.NameAttribute(
                            NameOID.ORGANIZATIONAL_UNIT_NAME, "Authenticator Attestation"
                        ),
                        x509.NameAttribute(NameOID.COMMON_NAME, "Test Attestation Key"),
                    ]
                )
            )
            .issuer_name(root.subject)
            .public_key(key.public_key())
            .serial_number(x509.random_serial_number())
            .add_extension(x509.BasicConstraints(ca=False, path_length=None), critical=True)
        )
        if aaguid is not None:
            builder = builder.add_extension(
                x509.UnrecognizedExtension(AAGUID_EXTENSION, b"\x04\x10" + aaguid),
                critical=False,
            )
        certificate = builder.sign(self.key, hashes.SHA256())
        return certificate.public_bytes(serialization.Encoding.DER), key


def _valid(builder: x509.CertificateBuilder) -> x509.CertificateBuilder:
    """Return ``builder`` with the fixed validity window every minted certificate has."""
    return builder.not_valid_before(NOT_BEFORE).not_valid_after(NOT_AFTER)

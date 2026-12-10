"""An attestation's certificates weighed against the roots an application trusts."""

from __future__ import annotations

from typing import TYPE_CHECKING, Final

from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import ExtensionOID

from xtr_security_webauthn.exception.invalid_configuration_error import InvalidConfigurationError

if TYPE_CHECKING:
    from collections.abc import Iterable, Sequence
    from datetime import datetime

__all__ = ["MAX_PATH_LENGTH", "chains_to_anchor", "read_trust_anchors", "signed_over_sha1"]

MAX_PATH_LENGTH: Final = 5
"""The most certificates an attestation's path may hold; real ones hold one to three."""

_MIN_RSA_KEY_SIZE: Final = 2048
"""The fewest bits an RSA key on the way may have."""

_UNDERSTOOD: Final = frozenset(
    {
        ExtensionOID.BASIC_CONSTRAINTS,
        ExtensionOID.KEY_USAGE,
        ExtensionOID.EXTENDED_KEY_USAGE,
        ExtensionOID.SUBJECT_ALTERNATIVE_NAME,
        ExtensionOID.CERTIFICATE_POLICIES,
    }
)
"""The extensions a certificate may mark critical.

Basic constraints and key usage are read here; an attestation certificate's
extended key usage and names are its format's to read; and no policy is
required, so every policy satisfies. Any other critical extension — name
constraints, policy constraints among them — asks for a check this one does
not make, and breaks the chain.
"""


def read_trust_anchors(anchors: Sequence[bytes]) -> tuple[bytes, ...]:
    """Return ``anchors`` once each reads as a certificate, its extensions included.

    An anchor that does not read would trust nothing — every attestation
    weighed against it untrusted, and nothing saying why — so it is refused
    where the anchors are taken in, naming the one at fault.

    Raises:
        InvalidConfigurationError: When an anchor is no DER certificate, or
            one of its extensions does not read.
    """
    for index, anchor in enumerate(anchors):
        try:
            _ = x509.load_der_x509_certificate(anchor).extensions
        except Exception as error:
            raise InvalidConfigurationError(
                f'The setting "trust_anchors"[{index}] does not read as a DER certificate, its '
                "extensions included; name each root as its DER bytes."
            ) from error
    return tuple(anchors)


def chains_to_anchor(trust_path: Sequence[bytes], anchors: Sequence[bytes], at: datetime) -> bool:
    """Tell whether the certificates of ``trust_path`` lead to one of ``anchors`` at ``at``.

    The path is read leaf first, five certificates at most: each must be
    issued by the next until one is an anchor itself or is issued by one. An
    issuer — an anchor included — must be an authority, allowed by its key
    usage to sign certificates and by its path length to have as many
    authorities below it; it must hold no RSA key under 2048 bits, and sign
    over a hash other than SHA-1. Every certificate on the way, and the
    anchor, must be valid at ``at`` and mark no extension critical that this
    check does not understand.

    Total: the certificates are untrusted input, so anything reading them
    raises — an extension twice, an extension that does not parse, a key or
    an algorithm cryptography does not know — is a path that leads nowhere,
    never an error.
    """
    try:
        return _chains(trust_path, anchors, at)
    except Exception:  # noqa: BLE001 -- untrusted certificates: whatever reading one raises is an untrusted path, never an error out of the ceremony
        return False


def signed_over_sha1(certificate: x509.Certificate) -> bool:
    """Tell whether ``certificate`` was signed over SHA-1, a hash collisions are made for."""
    return isinstance(certificate.signature_hash_algorithm, hashes.SHA1)


def _chains(trust_path: Sequence[bytes], anchors: Sequence[bytes], at: datetime) -> bool:
    """Weigh the path as :func:`chains_to_anchor` says, letting what reading raises out."""
    if not trust_path or len(trust_path) > MAX_PATH_LENGTH:
        return False
    path = [x509.load_der_x509_certificate(der) for der in trust_path]
    roots = [root for root in map(x509.load_der_x509_certificate, anchors) if _acceptable(root, at)]
    trusted = {root.public_bytes(serialization.Encoding.DER) for root in roots}
    for index, certificate in enumerate(path):
        if not _acceptable(certificate, at):
            return False
        if index and not _issued(path[index - 1], certificate, below=index - 1):
            return False
        if certificate.public_bytes(serialization.Encoding.DER) in trusted or any(
            _issued(certificate, root, below=index) for root in roots
        ):
            return True
    return False


def _acceptable(certificate: x509.Certificate, at: datetime) -> bool:
    """Tell whether ``certificate`` may stand on a path at ``at``, whatever its place."""
    key = certificate.public_key()
    return (
        certificate.not_valid_before_utc <= at <= certificate.not_valid_after_utc
        and _understood(certificate.extensions)
        and not (isinstance(key, rsa.RSAPublicKey) and key.key_size < _MIN_RSA_KEY_SIZE)
    )


def _understood(extensions: Iterable[x509.Extension[x509.ExtensionType]]) -> bool:
    """Tell whether every extension marked critical among ``extensions`` is understood."""
    return all(extension.oid in _UNDERSTOOD for extension in extensions if extension.critical)


def _issued(child: x509.Certificate, issuer: x509.Certificate, *, below: int) -> bool:
    """Tell whether ``issuer``, ``below`` authorities above the leaf, signed ``child``."""
    return _may_issue(issuer, below) and not signed_over_sha1(child) and _signed(child, issuer)


def _may_issue(issuer: x509.Certificate, below: int) -> bool:
    """Tell whether ``issuer`` is an authority allowed ``below`` authorities under it.

    Its basic constraints must make it an authority whose path length, when
    it sets one, covers them; its key usage, when it carries one, must allow
    signing certificates.
    """
    extensions = issuer.extensions
    try:
        constraints = extensions.get_extension_for_class(x509.BasicConstraints).value
    except x509.ExtensionNotFound:
        return False
    if not constraints.ca or (
        constraints.path_length is not None and constraints.path_length < below
    ):
        return False
    try:
        usage = extensions.get_extension_for_class(x509.KeyUsage).value
    except x509.ExtensionNotFound:
        return True
    return usage.key_cert_sign


def _signed(child: x509.Certificate, issuer: x509.Certificate) -> bool:
    """Tell whether ``issuer`` signed ``child``, under the name ``child`` gives its issuer."""
    try:
        child.verify_directly_issued_by(issuer)
    except Exception:  # noqa: BLE001 -- an issuer that does not match, a signature that fails, a key cryptography cannot check: each is a certificate not issued by it, and another anchor may still be its issuer
        return False
    return True

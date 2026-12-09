"""An attestation's certificates weighed against the roots an application trusts."""

from __future__ import annotations

from typing import TYPE_CHECKING

from cryptography import x509
from cryptography.hazmat.primitives import serialization

if TYPE_CHECKING:
    from collections.abc import Sequence
    from datetime import datetime

__all__ = ["chains_to_anchor"]


def chains_to_anchor(trust_path: Sequence[bytes], anchors: Sequence[bytes], at: datetime) -> bool:
    """Tell whether the certificates of ``trust_path`` lead to one of ``anchors`` at ``at``.

    The path is read leaf first: each certificate must be issued by the next,
    which must be an authority, until one is an anchor itself or is issued by
    one. Every certificate on the way, and the anchor, must be valid at ``at``.
    Anything that does not read as a certificate leads nowhere.
    """
    path = _certificates(trust_path)
    roots = [root for root in _certificates(anchors) or () if _valid(root, at)]
    if not path or not roots:
        return False
    trusted = {root.public_bytes(serialization.Encoding.DER) for root in roots}
    for index, certificate in enumerate(path):
        if not _valid(certificate, at) or (index and not _links(path[index - 1], certificate)):
            return False
        if certificate.public_bytes(serialization.Encoding.DER) in trusted or any(
            _issued(certificate, root) for root in roots
        ):
            return True
    return False


def _certificates(ders: Sequence[bytes]) -> list[x509.Certificate] | None:
    """Return ``ders`` read as certificates, or ``None`` when one does not read as one."""
    try:
        return [x509.load_der_x509_certificate(der) for der in ders]
    except ValueError:
        return None


def _valid(certificate: x509.Certificate, at: datetime) -> bool:
    """Tell whether ``certificate`` is within its validity at ``at``."""
    return certificate.not_valid_before_utc <= at <= certificate.not_valid_after_utc


def _links(child: x509.Certificate, issuer: x509.Certificate) -> bool:
    """Tell whether ``issuer``, an authority, issued ``child``: one link of the chain."""
    return _is_authority(issuer) and _issued(child, issuer)


def _is_authority(certificate: x509.Certificate) -> bool:
    """Tell whether ``certificate`` may issue others: an authority by its basic constraints."""
    try:
        constraints = certificate.extensions.get_extension_for_class(x509.BasicConstraints)
    except x509.ExtensionNotFound:
        return False
    return constraints.value.ca


def _issued(child: x509.Certificate, issuer: x509.Certificate) -> bool:
    """Tell whether ``issuer`` signed ``child``, under the name ``child`` gives its issuer."""
    try:
        child.verify_directly_issued_by(issuer)
    except Exception:  # noqa: BLE001 -- an issuer that does not match, a signature that fails, a key cryptography cannot check: each is a certificate not issued by it
        return False
    return True

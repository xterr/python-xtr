"""What a registration's attestation proved about the authenticator."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["AttestationType"]


@unique
class AttestationType(StrEnum):
    """What a registration's attestation statement proved about the authenticator that made it.

    Only a basic attestation verified against a trust anchor the application
    configured says the key is held by hardware of a known make; the others
    say less, down to nothing at all.
    """

    NONE = "none"
    """No statement: nothing is known of the authenticator."""

    SELF = "self"
    """Signed by the credential's own key: the response is whole, its maker unknown."""

    BASIC = "basic"
    """Signed by a key the authenticator's make shares, under a certificate chain."""

    ATTESTATION_CA = "attca"
    """Signed by a key an attestation authority certified for this one authenticator."""

    ANONYMIZATION_CA = "anonca"
    """Signed under a certificate an anonymising authority made for this one credential."""

"""How much the server asks to learn about the authenticator."""

from __future__ import annotations

from enum import StrEnum, unique

__all__ = ["AttestationConveyancePreference"]


@unique
class AttestationConveyancePreference(StrEnum):
    """How much a registration asks the authenticator to prove about what it is.

    ``none`` asks nothing and is what most sites want: the browser may strip
    the statement anyway, and a statement proves something only against trust
    anchors the application configured.
    """

    NONE = "none"
    """Ask for no attestation."""

    INDIRECT = "indirect"
    """Take an attestation the browser may have anonymised."""

    DIRECT = "direct"
    """Ask for the authenticator's own attestation."""

    ENTERPRISE = "enterprise"
    """Ask for an attestation that may identify the device, for managed fleets."""

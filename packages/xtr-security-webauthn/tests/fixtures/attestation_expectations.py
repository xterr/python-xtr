"""What each recorded attestation proves: its type, whether it is trusted, and the proof it earns.

A table the tests read row by row. Trust is weighed twice for each vector: with
no trust anchor configured, and with the root its chain ends at, at a moment
every certificate of the chain is valid. The possession method is the one a
sign-in with the credential records (``swk``, ``pop`` or ``hwk``): every
recorded authenticator reported its credential as device-bound (BE unset), so it
is ``hwk`` only where the attestation is trusted.
"""

from __future__ import annotations

import datetime
from dataclasses import dataclass

from tests.fixtures.attestation_anchors import (
    APPLE_WEBAUTHN_ROOT,
    MICROSOFT_TPM_ROOT,
    YUBICO_U2F_ROOT,
)
from tests.fixtures.attestation_vectors import (
    APPLE,
    FIDO_U2F,
    NONE,
    PACKED_BASIC,
    TPM,
    RecordedAttestation,
)
from xtr_security_webauthn.attestation_type import AttestationType

__all__ = ["EXPECTATIONS", "Expectation"]


@dataclass(frozen=True, slots=True)
class Expectation:
    """What one recorded attestation is expected to prove.

    Attributes:
        name: The vector's name, for the test's id.
        vector: The recorded attestation.
        attestation_type: The type its statement proves.
        anchor: The published root its chain ends at, or ``None`` when no
            root is published for it (or it has no chain).
        trusted_with_anchor: Whether it is trusted with that root configured;
            the CA types never are (D12).
        checked_at: A moment at which every certificate of its chain is valid.
        possession_without_anchor: The possession method with no anchor.
        possession_with_anchor: The possession method with the anchor, or
            ``None`` when there is no anchor to configure.
        backup_eligible: Whether the authenticator reported the credential
            as one that may be synced.
    """

    name: str
    vector: RecordedAttestation
    attestation_type: AttestationType
    anchor: bytes | None
    trusted_with_anchor: bool
    checked_at: datetime.datetime
    possession_without_anchor: str
    possession_with_anchor: str | None
    backup_eligible: bool = False


_NOW = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)

EXPECTATIONS: tuple[Expectation, ...] = (
    Expectation(
        name="none",
        vector=NONE,
        attestation_type=AttestationType.NONE,
        anchor=None,
        trusted_with_anchor=False,
        checked_at=_NOW,
        possession_without_anchor="pop",
        possession_with_anchor=None,
    ),
    Expectation(
        name="packed-x5c",
        vector=PACKED_BASIC,
        attestation_type=AttestationType.BASIC,
        anchor=None,
        trusted_with_anchor=False,
        checked_at=datetime.datetime(2018, 6, 1, tzinfo=datetime.UTC),
        possession_without_anchor="pop",
        possession_with_anchor=None,
    ),
    Expectation(
        name="fido-u2f",
        vector=FIDO_U2F,
        attestation_type=AttestationType.BASIC,
        anchor=YUBICO_U2F_ROOT,
        trusted_with_anchor=True,
        checked_at=_NOW,
        possession_without_anchor="pop",
        possession_with_anchor="hwk",
    ),
    Expectation(
        name="tpm",
        vector=TPM,
        attestation_type=AttestationType.ATTESTATION_CA,
        anchor=MICROSOFT_TPM_ROOT,
        trusted_with_anchor=False,
        checked_at=_NOW,
        possession_without_anchor="pop",
        possession_with_anchor="pop",
    ),
    Expectation(
        name="apple",
        vector=APPLE,
        attestation_type=AttestationType.ANONYMIZATION_CA,
        anchor=APPLE_WEBAUTHN_ROOT,
        trusted_with_anchor=False,
        checked_at=datetime.datetime(2020, 12, 29, tzinfo=datetime.UTC),
        possession_without_anchor="pop",
        possession_with_anchor="pop",
    ),
)
"""One row per recorded attestation the package accepts."""

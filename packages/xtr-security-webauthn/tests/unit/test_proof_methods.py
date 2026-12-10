"""The methods a passkey sign-in proved, from what the registration stored."""

from __future__ import annotations

import datetime

import pytest

from tests.fixtures.attestation_expectations import EXPECTATIONS, Expectation
from xtr_security_webauthn._proof_methods import proof_methods
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.model.credential_record import CredentialRecord

_CREATED_AT = datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)


def _record(
    attestation_type: AttestationType = AttestationType.NONE,
    *,
    trusted: bool = False,
    backup_eligible: bool = False,
) -> CredentialRecord:
    return CredentialRecord(
        b"\x01" * 16,
        b"\x02" * 32,
        b"key",
        created_at=_CREATED_AT,
        attestation_type=attestation_type,
        attestation_trusted=trusted,
        backup_eligible=backup_eligible,
    )


def test_a_syncable_passkey_proves_a_software_key() -> None:
    record = _record(AttestationType.BASIC, trusted=True, backup_eligible=True)

    assert proof_methods(record, user_verified=False) == ("swk", "user")


@pytest.mark.parametrize(
    ("attestation_type", "trusted"),
    [
        (AttestationType.NONE, False),
        (AttestationType.SELF, False),
        (AttestationType.BASIC, False),
        (AttestationType.ATTESTATION_CA, True),
        (AttestationType.ANONYMIZATION_CA, True),
    ],
    ids=["none", "self", "basic-untrusted", "attestation-ca", "anonymisation-ca"],
)
def test_a_device_bound_passkey_not_proven_hardware_proves_possession(
    attestation_type: AttestationType, trusted: bool
) -> None:
    record = _record(attestation_type, trusted=trusted)

    assert proof_methods(record, user_verified=False) == ("pop", "user")


def test_a_device_bound_passkey_under_a_trusted_basic_attestation_proves_a_hardware_key() -> None:
    record = _record(AttestationType.BASIC, trusted=True)

    assert proof_methods(record, user_verified=False) == ("hwk", "user")


def test_a_user_verified_sign_in_proves_multiple_factors() -> None:
    assert proof_methods(_record(), user_verified=True) == ("pop", "user", "mfa")


def _id(expectation: Expectation) -> str:
    return expectation.name


@pytest.mark.parametrize("expectation", EXPECTATIONS, ids=_id)
def test_each_recorded_attestation_proves_what_its_table_says(expectation: Expectation) -> None:
    without_anchor = _record(
        expectation.attestation_type, backup_eligible=expectation.backup_eligible
    )
    with_anchor = _record(
        expectation.attestation_type,
        trusted=expectation.trusted_with_anchor,
        backup_eligible=expectation.backup_eligible,
    )

    assert proof_methods(without_anchor, user_verified=False)[0] == (
        expectation.possession_without_anchor
    )
    if expectation.possession_with_anchor is not None:
        assert proof_methods(with_anchor, user_verified=False)[0] == (
            expectation.possession_with_anchor
        )

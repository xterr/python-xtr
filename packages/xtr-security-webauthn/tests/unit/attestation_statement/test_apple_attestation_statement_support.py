"""The ``apple`` attestation format, verified."""

from __future__ import annotations

import pytest

from tests.fixtures.attestation_vectors import APPLE, NONE
from xtr_security_webauthn.attestation_statement.apple_attestation_statement_support import (
    AppleAttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.exception import UnsupportedFeatureError


def test_it_is_named_after_its_format() -> None:
    assert AppleAttestationStatementSupport().name() == "apple"


def test_it_verifies_a_recorded_statement_of_its_format() -> None:
    statement = AppleAttestationStatementSupport().verify(
        APPLE.attestation_object(), APPLE.client_data_hash
    )

    assert statement.fmt == "apple"
    assert statement.attestation_type is AttestationType.ANONYMIZATION_CA
    assert len(statement.trust_path) == 2


def test_it_refuses_a_statement_of_another_format() -> None:
    attestation_object = NONE.attestation_object()

    with pytest.raises(UnsupportedFeatureError):
        _ = AppleAttestationStatementSupport().verify(attestation_object, NONE.client_data_hash)

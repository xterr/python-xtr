"""The ``packed`` attestation format, verified."""

from __future__ import annotations

import pytest

from tests.fixtures.attestation_vectors import NONE, PACKED_BASIC
from xtr_security_webauthn.attestation_statement.packed_attestation_statement_support import (
    PackedAttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.exception import UnsupportedFeatureError


def test_it_is_named_after_its_format() -> None:
    assert PackedAttestationStatementSupport().name() == "packed"


def test_it_verifies_a_recorded_statement_of_its_format() -> None:
    statement = PackedAttestationStatementSupport().verify(
        PACKED_BASIC.attestation_object(), PACKED_BASIC.client_data_hash
    )

    assert statement.fmt == "packed"
    assert statement.attestation_type is AttestationType.BASIC
    assert len(statement.trust_path) == 1


def test_it_refuses_a_statement_of_another_format() -> None:
    attestation_object = NONE.attestation_object()

    with pytest.raises(UnsupportedFeatureError):
        _ = PackedAttestationStatementSupport().verify(attestation_object, NONE.client_data_hash)

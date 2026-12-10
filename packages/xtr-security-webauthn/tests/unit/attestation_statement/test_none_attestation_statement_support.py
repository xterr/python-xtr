"""The ``none`` attestation format, verified."""

from __future__ import annotations

import pytest

from tests.fixtures.attestation_vectors import NONE, PACKED_BASIC
from xtr_security_webauthn.attestation_statement.none_attestation_statement_support import (
    NoneAttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.exception import UnsupportedFeatureError


def test_it_is_named_after_its_format() -> None:
    assert NoneAttestationStatementSupport().name() == "none"


def test_it_verifies_a_recorded_statement_of_its_format() -> None:
    statement = NoneAttestationStatementSupport().verify(
        NONE.attestation_object(), NONE.client_data_hash
    )

    assert statement.fmt == "none"
    assert statement.attestation_type is AttestationType.NONE
    assert len(statement.trust_path) == 0


def test_it_refuses_a_statement_of_another_format() -> None:
    attestation_object = PACKED_BASIC.attestation_object()
    support = NoneAttestationStatementSupport()

    with pytest.raises(UnsupportedFeatureError):
        _ = support.verify(attestation_object, PACKED_BASIC.client_data_hash)

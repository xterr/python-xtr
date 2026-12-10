"""The ``tpm`` attestation format, verified."""

from __future__ import annotations

import pytest

from tests.fixtures.attestation_vectors import NONE, TPM
from xtr_security_webauthn.attestation_statement.tpm_attestation_statement_support import (
    TpmAttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.exception import UnsupportedFeatureError


def test_it_is_named_after_its_format() -> None:
    assert TpmAttestationStatementSupport().name() == "tpm"


def test_it_verifies_a_recorded_statement_of_its_format() -> None:
    statement = TpmAttestationStatementSupport().verify(
        TPM.attestation_object(), TPM.client_data_hash
    )

    assert statement.fmt == "tpm"
    assert statement.attestation_type is AttestationType.ATTESTATION_CA
    assert len(statement.trust_path) == 2


def test_it_refuses_a_statement_of_another_format() -> None:
    attestation_object = NONE.attestation_object()

    with pytest.raises(UnsupportedFeatureError):
        _ = TpmAttestationStatementSupport().verify(attestation_object, NONE.client_data_hash)

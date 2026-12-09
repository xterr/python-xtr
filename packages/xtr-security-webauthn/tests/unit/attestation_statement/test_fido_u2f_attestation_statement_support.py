"""The ``fido-u2f`` attestation format, verified."""

from __future__ import annotations

import pytest

from tests.fixtures.attestation_vectors import FIDO_U2F, NONE
from xtr_security_webauthn.attestation_statement.fido_u2f_attestation_statement_support import (
    FidoU2fAttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.exception import UnsupportedFeatureError


def test_it_is_named_after_its_format() -> None:
    assert FidoU2fAttestationStatementSupport().name() == "fido-u2f"


def test_it_verifies_a_recorded_statement_of_its_format() -> None:
    statement = FidoU2fAttestationStatementSupport().verify(
        FIDO_U2F.attestation_object(), FIDO_U2F.client_data_hash
    )

    assert statement.fmt == "fido-u2f"
    assert statement.attestation_type is AttestationType.BASIC
    assert len(statement.trust_path) == 1


def test_it_refuses_a_statement_of_another_format() -> None:
    attestation_object = NONE.attestation_object()

    with pytest.raises(UnsupportedFeatureError):
        _ = FidoU2fAttestationStatementSupport().verify(attestation_object, NONE.client_data_hash)

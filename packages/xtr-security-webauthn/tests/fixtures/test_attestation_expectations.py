"""The recorded attestations, their published roots and what each is expected to prove agree."""

from __future__ import annotations

import pytest
from cryptography import x509

from tests.fixtures.attestation_expectations import EXPECTATIONS, Expectation
from xtr_security_webauthn import _fido2


def _id(expectation: Expectation) -> str:
    return expectation.name


@pytest.mark.parametrize("expectation", EXPECTATIONS, ids=_id)
def test_each_vector_proves_the_type_it_is_expected_to(expectation: Expectation) -> None:
    vector = expectation.vector

    verified, _, _ = _fido2.verify_attestation(vector.attestation_object(), vector.client_data_hash)

    assert verified is expectation.attestation_type


@pytest.mark.parametrize(
    "expectation", [row for row in EXPECTATIONS if row.anchor is not None], ids=_id
)
def test_each_published_root_issued_the_last_certificate_of_its_chain(
    expectation: Expectation,
) -> None:
    vector = expectation.vector
    _, trust_path, _ = _fido2.verify_attestation(
        vector.attestation_object(), vector.client_data_hash
    )
    assert expectation.anchor is not None

    root = x509.load_der_x509_certificate(expectation.anchor)

    x509.load_der_x509_certificate(trust_path[-1]).verify_directly_issued_by(root)


@pytest.mark.parametrize(
    "expectation", [row for row in EXPECTATIONS if row.anchor is not None], ids=_id
)
def test_every_certificate_of_a_chain_is_valid_when_it_is_checked(
    expectation: Expectation,
) -> None:
    vector = expectation.vector
    _, trust_path, _ = _fido2.verify_attestation(
        vector.attestation_object(), vector.client_data_hash
    )
    assert expectation.anchor is not None

    for der in (*trust_path, expectation.anchor):
        certificate = x509.load_der_x509_certificate(der)
        assert certificate.not_valid_before_utc <= expectation.checked_at
        assert expectation.checked_at <= certificate.not_valid_after_utc


@pytest.mark.parametrize("expectation", EXPECTATIONS, ids=_id)
def test_the_backup_eligibility_is_the_one_the_vector_reported(expectation: Expectation) -> None:
    data = _fido2.read_authenticator_data(expectation.vector.authenticator_data)

    assert data.backup_eligible is expectation.backup_eligible

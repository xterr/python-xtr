"""An attestation is trusted only when it is basic and chains to a configured root."""

from __future__ import annotations

import datetime
from typing import Literal

import pytest
from xtr_clock import MockClock

from tests.fixtures.attestation_expectations import EXPECTATIONS, Expectation
from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.certificates import CertificateAuthority
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn import _fido2
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.ceremony_step.ceremony_context import CeremonyContext
from xtr_security_webauthn.ceremony_step.check_attestation_format_is_known_and_valid import (
    CheckAttestationFormatIsKnownAndValid,
)
from xtr_security_webauthn.ceremony_step.check_attestation_trust import CheckAttestationTrust
from xtr_security_webauthn.exception import InvalidConfigurationError

_NOW = MockClock(datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC))


def _id(expectation: Expectation) -> str:
    return expectation.name


def _registered(
    authority: CertificateAuthority, attestation: Literal["none", "self", "basic"]
) -> CeremonyContext:
    authenticator = VirtualAuthenticator(certificate_authority=authority)
    document, _ = authenticator.create(CHALLENGE, USER_HANDLE, attestation=attestation)
    context = creation_context(document)
    CheckAttestationFormatIsKnownAndValid().process(context)
    return context


def test_a_basic_attestation_under_a_configured_root_is_trusted() -> None:
    authority = CertificateAuthority.mint()
    context = _registered(authority, "basic")

    CheckAttestationTrust((authority.root,), _NOW).process(context)

    assert context.attestation_trusted


def test_a_basic_attestation_signed_with_rs1_is_never_trusted() -> None:
    authority = CertificateAuthority.mint()
    context = _registered(authority, "basic")
    context.attestation_algorithm = -65535

    CheckAttestationTrust((authority.root,), _NOW).process(context)

    assert not context.attestation_trusted


def test_a_basic_attestation_signed_with_another_algorithm_is_trusted() -> None:
    authority = CertificateAuthority.mint()
    context = _registered(authority, "basic")
    context.attestation_algorithm = -7

    CheckAttestationTrust((authority.root,), _NOW).process(context)

    assert context.attestation_trusted


def test_a_basic_attestation_with_no_root_configured_is_not() -> None:
    context = _registered(CertificateAuthority.mint(), "basic")

    CheckAttestationTrust((), _NOW).process(context)

    assert not context.attestation_trusted


def test_a_basic_attestation_under_another_root_is_not() -> None:
    context = _registered(CertificateAuthority.mint(), "basic")

    CheckAttestationTrust((CertificateAuthority.mint().root,), _NOW).process(context)

    assert not context.attestation_trusted


def test_a_basic_attestation_out_of_its_certificate_validity_is_not() -> None:
    authority = CertificateAuthority.mint()
    context = _registered(authority, "basic")
    later = MockClock(datetime.datetime(2051, 1, 1, tzinfo=datetime.UTC))

    CheckAttestationTrust((authority.root,), later).process(context)

    assert not context.attestation_trusted


@pytest.mark.parametrize("attestation", ["none", "self"])
def test_an_attestation_without_a_chain_is_not(attestation: Literal["none", "self"]) -> None:
    authority = CertificateAuthority.mint()
    context = _registered(authority, attestation)

    CheckAttestationTrust((authority.root,), _NOW).process(context)

    assert not context.attestation_trusted


def test_a_trust_anchor_that_does_not_read_is_refused_rather_than_trusting_nothing() -> None:
    with pytest.raises(InvalidConfigurationError, match="trust_anchors"):
        _ = CheckAttestationTrust((CertificateAuthority.mint().root, b"\x30\x00"), _NOW)


def _with_vector(expectation: Expectation) -> CeremonyContext:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    context = creation_context(document)
    vector = expectation.vector
    attestation_type, trust_path, _ = _fido2.verify_attestation(
        vector.attestation_object(), vector.client_data_hash
    )
    context.attestation_type = attestation_type
    context.trust_path = trust_path
    return context


@pytest.mark.parametrize("expectation", EXPECTATIONS, ids=_id)
def test_no_recorded_attestation_is_trusted_without_its_root(expectation: Expectation) -> None:
    context = _with_vector(expectation)

    CheckAttestationTrust((), MockClock(expectation.checked_at)).process(context)

    assert context.attestation_type is expectation.attestation_type
    assert not context.attestation_trusted


@pytest.mark.parametrize(
    "expectation", [row for row in EXPECTATIONS if row.anchor is not None], ids=_id
)
def test_a_recorded_attestation_with_its_root_is_trusted_as_expected(
    expectation: Expectation,
) -> None:
    context = _with_vector(expectation)
    assert expectation.anchor is not None

    CheckAttestationTrust((expectation.anchor,), MockClock(expectation.checked_at)).process(context)

    assert context.attestation_trusted is expectation.trusted_with_anchor


@pytest.mark.parametrize(
    "attestation_type", [AttestationType.ATTESTATION_CA, AttestationType.ANONYMIZATION_CA]
)
def test_the_authority_types_are_never_trusted_even_under_a_configured_root(
    attestation_type: AttestationType,
) -> None:
    authority = CertificateAuthority.mint()
    context = _registered(authority, "basic")
    context.attestation_type = attestation_type

    CheckAttestationTrust((authority.root,), _NOW).process(context)

    assert not context.attestation_trusted

"""The two ceremonies, their steps in WebAuthn's order, over one configuration."""

from __future__ import annotations

import datetime
from typing import cast

import pytest
from xtr_clock import MockClock

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_options,
    record_of,
    request_options,
)
from tests.support.certificates import CertificateAuthority
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.ceremony_step._assertion_signature_verifier import (
    AssertionSignatureVerifier,
)
from xtr_security_webauthn.ceremony_step.ceremony_step_manager_factory import (
    CeremonyStepManagerFactory,
)
from xtr_security_webauthn.ceremony_step.check_algorithm import CheckAlgorithm
from xtr_security_webauthn.ceremony_step.check_allowed_credential_list import (
    CheckAllowedCredentialList,
)
from xtr_security_webauthn.ceremony_step.check_allowed_origins import CheckAllowedOrigins
from xtr_security_webauthn.ceremony_step.check_attestation_format_is_known_and_valid import (
    CheckAttestationFormatIsKnownAndValid,
)
from xtr_security_webauthn.ceremony_step.check_attestation_trust import CheckAttestationTrust
from xtr_security_webauthn.ceremony_step.check_backup_bits_are_consistent import (
    CheckBackupBitsAreConsistent,
)
from xtr_security_webauthn.ceremony_step.check_backup_eligibility_is_unchanged import (
    CheckBackupEligibilityIsUnchanged,
)
from xtr_security_webauthn.ceremony_step.check_challenge import CheckChallenge
from xtr_security_webauthn.ceremony_step.check_client_data_collector_type import (
    CheckClientDataCollectorType,
)
from xtr_security_webauthn.ceremony_step.check_counter import CheckCounter
from xtr_security_webauthn.ceremony_step.check_credential_id import CheckCredentialId
from xtr_security_webauthn.ceremony_step.check_credential_id_matches_attested_data import (
    CheckCredentialIdMatchesAttestedData,
)
from xtr_security_webauthn.ceremony_step.check_extensions import CheckExtensions
from xtr_security_webauthn.ceremony_step.check_has_attested_credential_data import (
    CheckHasAttestedCredentialData,
)
from xtr_security_webauthn.ceremony_step.check_relying_party_id_hash import (
    CheckRelyingPartyIdHash,
)
from xtr_security_webauthn.ceremony_step.check_signature import CheckSignature
from xtr_security_webauthn.ceremony_step.check_top_origin import CheckTopOrigin
from xtr_security_webauthn.ceremony_step.check_user_handle import CheckUserHandle
from xtr_security_webauthn.ceremony_step.check_user_verification import CheckUserVerification
from xtr_security_webauthn.ceremony_step.check_user_was_present import CheckUserWasPresent
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError
from xtr_security_webauthn.public_key_credential import PublicKeyCredential

_SHARED = (
    CheckClientDataCollectorType,
    CheckChallenge,
    CheckAllowedOrigins,
    CheckTopOrigin,
    CheckRelyingPartyIdHash,
    CheckUserWasPresent,
    CheckUserVerification,
    CheckBackupBitsAreConsistent,
)


class _AlwaysVerifies:
    def verify(self, public_key: bytes, signed_data: bytes, signature: bytes) -> bool:
        del public_key, signed_data, signature
        return True


def test_a_registration_runs_every_step_in_order() -> None:
    steps = CeremonyStepManagerFactory().creation_ceremony().steps

    assert [type(step) for step in steps] == [
        *_SHARED,
        CheckAlgorithm,
        CheckHasAttestedCredentialData,
        CheckCredentialIdMatchesAttestedData,
        CheckAttestationFormatIsKnownAndValid,
        CheckAttestationTrust,
        CheckCredentialId,
        CheckExtensions,
    ]


def test_a_sign_in_runs_every_step_in_order() -> None:
    steps = CeremonyStepManagerFactory().request_ceremony().steps

    assert [type(step) for step in steps] == [
        CheckAllowedCredentialList,
        CheckUserHandle,
        *_SHARED,
        CheckExtensions,
        CheckSignature,
        CheckBackupEligibilityIsUnchanged,
        CheckCounter,
    ]


def test_a_well_formed_registration_passes_every_step() -> None:
    authority = CertificateAuthority.mint()
    factory = CeremonyStepManagerFactory(
        trust_anchors=(authority.root,),
        clock=MockClock(datetime.datetime(2026, 1, 1, tzinfo=datetime.UTC)),
    )
    document, _ = VirtualAuthenticator(certificate_authority=authority).create(
        CHALLENGE, USER_HANDLE, attestation="basic"
    )

    context = factory.creation_ceremony().check(
        PublicKeyCredential.from_json(document), creation_options()
    )

    assert context.attestation_type is AttestationType.BASIC
    assert context.attestation_trusted
    assert context.discoverable is True


def test_a_well_formed_sign_in_passes_every_step() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE)

    manager = CeremonyStepManagerFactory().request_ceremony()

    _ = manager.check(
        PublicKeyCredential.from_json(document), request_options(), record=record_of(credential)
    )


def test_the_configured_origins_are_the_ones_checked() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE)
    factory = CeremonyStepManagerFactory(allowed_origins=("https://app.testserver",))

    with pytest.raises(AuthenticatorResponseVerificationError):
        _ = factory.request_ceremony().check(
            PublicKeyCredential.from_json(document), request_options(), record=record_of(credential)
        )


def test_the_signature_is_checked_by_the_verifier_it_is_handed() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, signature=b"\x30\x00")
    verifier = cast("AssertionSignatureVerifier", cast("object", _AlwaysVerifies()))
    manager = CeremonyStepManagerFactory(signature_verifier=verifier).request_ceremony()

    _ = manager.check(
        PublicKeyCredential.from_json(document), request_options(), record=record_of(credential)
    )

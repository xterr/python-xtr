"""The attestation statement is of a format accepted, and verifies in it."""

from __future__ import annotations

import base64
import json

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.certificates import CertificateAuthority
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.attestation_statement.attestation_statement_support_manager import (
    AttestationStatementSupportManager,
)
from xtr_security_webauthn.attestation_statement.none_attestation_statement_support import (
    NoneAttestationStatementSupport,
)
from xtr_security_webauthn.attestation_type import AttestationType
from xtr_security_webauthn.ceremony_step.check_attestation_format_is_known_and_valid import (
    CheckAttestationFormatIsKnownAndValid,
)
from xtr_security_webauthn.exception import AttestationStatementError, UnsupportedFeatureError


def test_a_none_statement_is_recorded_as_proving_nothing() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    context = creation_context(document)

    CheckAttestationFormatIsKnownAndValid().process(context)

    assert context.attestation_type is AttestationType.NONE
    assert context.trust_path == ()


def test_a_basic_statement_is_recorded_with_its_certificate() -> None:
    authenticator = VirtualAuthenticator(certificate_authority=CertificateAuthority.mint())
    document, _ = authenticator.create(CHALLENGE, USER_HANDLE, attestation="basic")
    context = creation_context(document)

    CheckAttestationFormatIsKnownAndValid().process(context)

    assert context.attestation_type is AttestationType.BASIC
    assert len(context.trust_path) == 1


def test_a_format_not_accepted_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, attestation="self")
    manager = AttestationStatementSupportManager([NoneAttestationStatementSupport()])

    with pytest.raises(UnsupportedFeatureError):
        CheckAttestationFormatIsKnownAndValid(manager).process(creation_context(document))


def test_a_statement_signed_over_other_client_data_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, attestation="self")
    response = document["response"]
    assert isinstance(response, dict)
    client_data = {
        "type": "webauthn.create",
        "challenge": base64.urlsafe_b64encode(CHALLENGE).rstrip(b"=").decode(),
        "origin": "https://testserver",
    }
    response["clientDataJSON"] = (
        base64.urlsafe_b64encode(json.dumps(client_data, indent=1).encode()).rstrip(b"=").decode()
    )

    with pytest.raises(AttestationStatementError):
        CheckAttestationFormatIsKnownAndValid().process(creation_context(document))

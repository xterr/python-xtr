"""The credential id posted is the one the authenticator attested."""

from __future__ import annotations

from dataclasses import replace

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_credential_id_matches_attested_data import (
    CheckCredentialIdMatchesAttestedData,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_the_attested_id_passes() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    CheckCredentialIdMatchesAttestedData().process(creation_context(document))


def test_a_raw_id_other_than_the_attested_one_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, raw_id=b"\x01" * 32)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckCredentialIdMatchesAttestedData().process(creation_context(document))


def test_a_registration_attesting_no_credential_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    context = creation_context(document)
    context.authenticator_data = replace(context.authenticator_data, attested_credential_data=None)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckCredentialIdMatchesAttestedData().process(context)

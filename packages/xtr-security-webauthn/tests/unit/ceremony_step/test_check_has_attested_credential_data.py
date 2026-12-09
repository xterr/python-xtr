"""A registration's authenticator data carries the credential it made."""

from __future__ import annotations

from dataclasses import replace

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_has_attested_credential_data import (
    CheckHasAttestedCredentialData,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_a_registration_carrying_its_credential_passes() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    CheckHasAttestedCredentialData().process(creation_context(document))


def test_a_registration_carrying_none_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)
    context = creation_context(document)
    context.authenticator_data = replace(context.authenticator_data, attested_credential_data=None)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckHasAttestedCredentialData().process(context)

"""A credential id is no longer than WebAuthn allows."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_credential_id import CheckCredentialId
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_the_longest_id_passes() -> None:
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, credential_id=b"\x01" * 1023
    )

    CheckCredentialId().process(creation_context(document))


def test_an_id_one_byte_longer_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, credential_id=b"\x01" * 1024
    )

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckCredentialId().process(creation_context(document))

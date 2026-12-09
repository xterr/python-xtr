"""A sign-in names a credential the options allowed, when they named any."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    record_of,
    request_context,
    request_options,
)
from tests.support.virtual_authenticator import VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_allowed_credential_list import (
    CheckAllowedCredentialList,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError
from xtr_security_webauthn.public_key_credential_descriptor import PublicKeyCredentialDescriptor


def test_a_usernameless_sign_in_allows_any_credential() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)

    context = request_context(authenticator.get(credential, CHALLENGE), record_of(credential))

    CheckAllowedCredentialList().process(context)


def test_a_listed_credential_passes() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    options = request_options(
        allow_credentials=(
            PublicKeyCredentialDescriptor(id=b"\x05" * 16),
            PublicKeyCredentialDescriptor(id=credential.credential_id),
        )
    )

    document = authenticator.get(credential, CHALLENGE)

    CheckAllowedCredentialList().process(request_context(document, record_of(credential), options))


def test_a_credential_not_listed_is_refused() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    options = request_options(allow_credentials=(PublicKeyCredentialDescriptor(id=b"\x05" * 16),))
    document = authenticator.get(credential, CHALLENGE)
    context = request_context(document, record_of(credential), options)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckAllowedCredentialList().process(context)

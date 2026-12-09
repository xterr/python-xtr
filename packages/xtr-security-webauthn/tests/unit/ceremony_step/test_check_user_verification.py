"""A ceremony asking for a verified user gets one."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import (
    CHALLENGE,
    USER_HANDLE,
    creation_context,
    creation_options,
    record_of,
    request_context,
    request_options,
)
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_user_verification import CheckUserVerification
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError
from xtr_security_webauthn.user_verification_requirement import UserVerificationRequirement

_REQUIRED = UserVerificationRequirement.REQUIRED
_UNVERIFIED = Flags(user_verified=False)


def test_a_verified_user_passes_where_verification_is_required() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    CheckUserVerification().process(
        creation_context(document, creation_options(user_verification=_REQUIRED))
    )


def test_an_unverified_user_passes_where_verification_is_only_preferred() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, flags=_UNVERIFIED)

    CheckUserVerification().process(creation_context(document))


def test_an_unverified_registration_is_refused_where_verification_is_required() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, flags=_UNVERIFIED)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckUserVerification().process(
            creation_context(document, creation_options(user_verification=_REQUIRED))
        )


def test_an_unverified_sign_in_is_refused_where_verification_is_required() -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    context = request_context(
        authenticator.get(credential, CHALLENGE, flags=_UNVERIFIED),
        record_of(credential),
        request_options(user_verification=_REQUIRED),
    )

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckUserVerification().process(context)

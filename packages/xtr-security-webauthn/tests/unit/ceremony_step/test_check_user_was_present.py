"""The authenticator tested that its user was there."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_user_was_present import CheckUserWasPresent
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


def test_a_present_user_passes() -> None:
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE)

    CheckUserWasPresent().process(creation_context(document))


def test_an_absent_user_is_refused() -> None:
    document, _ = VirtualAuthenticator().create(
        CHALLENGE, USER_HANDLE, flags=Flags(user_present=False)
    )

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckUserWasPresent().process(creation_context(document))

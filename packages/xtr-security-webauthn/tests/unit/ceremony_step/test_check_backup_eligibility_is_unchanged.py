"""A credential's backup eligibility, fixed at registration, never changes."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, record_of, request_context
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_backup_eligibility_is_unchanged import (
    CheckBackupEligibilityIsUnchanged,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


@pytest.mark.parametrize("eligible", [False, True])
def test_the_eligibility_registered_passes(eligible: bool) -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, flags=Flags(backup_eligible=eligible))

    context = request_context(document, record_of(credential, backup_eligible=eligible))

    CheckBackupEligibilityIsUnchanged().process(context)


@pytest.mark.parametrize("eligible", [False, True])
def test_a_changed_eligibility_is_refused(eligible: bool) -> None:
    authenticator = VirtualAuthenticator()
    _, credential = authenticator.create(CHALLENGE, USER_HANDLE)
    document = authenticator.get(credential, CHALLENGE, flags=Flags(backup_eligible=not eligible))

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckBackupEligibilityIsUnchanged().process(
            request_context(document, record_of(credential, backup_eligible=eligible))
        )

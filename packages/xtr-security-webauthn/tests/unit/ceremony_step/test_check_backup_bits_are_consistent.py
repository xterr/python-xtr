"""A credential that may not be synced is never reported synced."""

from __future__ import annotations

import pytest

from tests.support.ceremonies import CHALLENGE, USER_HANDLE, creation_context
from tests.support.virtual_authenticator import Flags, VirtualAuthenticator
from xtr_security_webauthn.ceremony_step.check_backup_bits_are_consistent import (
    CheckBackupBitsAreConsistent,
)
from xtr_security_webauthn.exception import AuthenticatorResponseVerificationError


@pytest.mark.parametrize(("eligible", "backed_up"), [(False, False), (True, False), (True, True)])
def test_consistent_backup_bits_pass(eligible: bool, backed_up: bool) -> None:
    flags = Flags(backup_eligible=eligible, backup_state=backed_up)
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, flags=flags)

    CheckBackupBitsAreConsistent().process(creation_context(document))


def test_a_synced_credential_that_may_not_be_synced_is_refused() -> None:
    flags = Flags(backup_eligible=False, backup_state=True)
    document, _ = VirtualAuthenticator().create(CHALLENGE, USER_HANDLE, flags=flags)

    with pytest.raises(AuthenticatorResponseVerificationError):
        CheckBackupBitsAreConsistent().process(creation_context(document))

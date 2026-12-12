"""Forgetting every passkey a user holds, in one call."""

from __future__ import annotations

from tests.support.announcements import Announcements
from xtr_security_webauthn.repository import in_memory
from xtr_security_webauthn.service.credentials_revoker import CredentialsRevoker
from xtr_security_webauthn.service.credentials_revoker_interface import (
    CredentialsRevokerInterface,
)


def test_the_shipped_revoker_satisfies_it() -> None:
    revoker = CredentialsRevoker(
        in_memory.CredentialRecordRepository(),
        in_memory.PublicKeyCredentialUserEntityRepository(),
        Announcements().dispatcher,
    )

    assert isinstance(revoker, CredentialsRevokerInterface)


def test_something_else_does_not() -> None:
    assert not isinstance(object(), CredentialsRevokerInterface)

"""Where authenticator-app enrolments are read, written, removed, and their time steps claimed."""

from __future__ import annotations

from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)
from xtr_security_two_factor.repository.totp_credential_repository_interface import (
    TotpCredentialRepositoryInterface,
)


def test_the_in_process_repository_answers_to_it() -> None:
    assert isinstance(TotpCredentialRepository(), TotpCredentialRepositoryInterface)


def test_an_object_storing_nothing_does_not() -> None:
    assert not isinstance(object(), TotpCredentialRepositoryInterface)

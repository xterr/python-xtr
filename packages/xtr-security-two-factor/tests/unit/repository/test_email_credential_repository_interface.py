"""Where the email addresses codes are sent to are read, written, confirmed and forgotten."""

from __future__ import annotations

from xtr_security_two_factor.repository.email_credential_repository_interface import (
    EmailCredentialRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)


def test_the_in_process_repository_answers_to_it() -> None:
    assert isinstance(EmailCredentialRepository(), EmailCredentialRepositoryInterface)


def test_an_object_storing_nothing_does_not() -> None:
    assert not isinstance(object(), EmailCredentialRepositoryInterface)

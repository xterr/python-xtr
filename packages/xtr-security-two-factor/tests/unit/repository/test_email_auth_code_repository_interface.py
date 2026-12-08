"""Where emailed codes are issued, read, spent, counted and swept."""

from __future__ import annotations

from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
    EmailAuthCodeRepositoryInterface,
)
from xtr_security_two_factor.repository.in_memory.email_auth_code_repository import (
    EmailAuthCodeRepository,
)


def test_the_in_process_repository_answers_to_it() -> None:
    assert isinstance(EmailAuthCodeRepository(), EmailAuthCodeRepositoryInterface)


def test_an_object_storing_nothing_does_not() -> None:
    assert not isinstance(object(), EmailAuthCodeRepositoryInterface)

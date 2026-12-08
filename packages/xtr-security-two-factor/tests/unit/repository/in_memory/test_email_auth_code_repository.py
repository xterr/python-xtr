"""Emailed codes kept in this process, each spent and counted by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_email_repository_contract.py``); this is what only
the in-process one does.
"""

from __future__ import annotations

import pytest

from tests.support.models import EARLIER, NOW, an_email_auth_code
from xtr_security_two_factor.repository.in_memory.email_auth_code_repository import (
    EmailAuthCodeRepository,
)

pytestmark = pytest.mark.anyio


async def test_it_hands_back_the_very_code_it_was_given() -> None:
    repository = EmailAuthCodeRepository()
    code = an_email_auth_code()

    await repository.issue(code)

    assert await repository.find_active("default", "ada", "sign_in", NOW) is code


async def test_of_two_codes_sent_at_one_instant_the_one_issued_last_is_the_last() -> None:
    repository = EmailAuthCodeRepository()
    await repository.issue(an_email_auth_code("first"))
    await repository.issue(an_email_auth_code("second"))

    last = await repository.find_last("default", "ada", "sign_in")

    assert last is not None
    assert last.get_identifier() == "second"


async def test_spending_a_copy_spends_the_held_code_too() -> None:
    repository = EmailAuthCodeRepository()
    held = an_email_auth_code()
    copy = an_email_auth_code()
    await repository.issue(held)

    assert await repository.spend(copy, NOW) is True
    assert held.get_used_at() == NOW
    assert copy.get_used_at() == NOW


async def test_the_last_sent_is_read_off_when_each_was_sent_not_when_it_was_issued() -> None:
    repository = EmailAuthCodeRepository()
    await repository.issue(an_email_auth_code("later", sent_at=NOW))
    await repository.issue(an_email_auth_code("earlier", sent_at=EARLIER))

    last = await repository.find_last("default", "ada", "sign_in")

    assert last is not None
    assert last.get_identifier() == "later"


async def test_a_wrong_try_against_a_copy_is_counted_on_the_held_code_too() -> None:
    repository = EmailAuthCodeRepository()
    held = an_email_auth_code()
    copy = an_email_auth_code()
    await repository.issue(held)

    assert await repository.record_failure(copy, 5, NOW) == 1
    assert held.get_attempts() == 1
    assert copy.get_attempts() == 1


async def test_its_reading_names_how_many_codes_it_holds_and_never_whose() -> None:
    repository = EmailAuthCodeRepository()
    await repository.issue(an_email_auth_code(user_identifier="grace"))

    assert repr(repository) == "EmailAuthCodeRepository(held=1)"

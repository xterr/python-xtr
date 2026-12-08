"""Email addresses kept in this process, a begun one confirmed by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_email_repository_contract.py``); this is what only
the in-process one does.
"""

from __future__ import annotations

import pytest

from tests.support.models import NOW, an_email_credential
from xtr_security_two_factor.repository.in_memory.email_credential_repository import (
    EmailCredentialRepository,
)

pytestmark = pytest.mark.anyio


async def test_it_hands_back_the_very_address_it_was_given() -> None:
    repository = EmailCredentialRepository()
    credential = an_email_credential(confirmed_at=NOW)

    await repository.save(credential)

    assert await repository.find("default", "ada") is credential


async def test_confirming_a_copy_confirms_the_held_address_too() -> None:
    repository = EmailCredentialRepository()
    held = an_email_credential()
    copy = an_email_credential()
    await repository.save(held)

    assert await repository.confirm(copy, NOW) is True
    assert held.get_confirmed_at() == NOW
    assert copy.get_confirmed_at() == NOW


async def test_its_reading_names_how_many_addresses_it_holds_and_never_whose() -> None:
    repository = EmailCredentialRepository()
    await repository.save(an_email_credential(user_identifier="grace"))

    assert repr(repository) == "EmailCredentialRepository(held=1)"

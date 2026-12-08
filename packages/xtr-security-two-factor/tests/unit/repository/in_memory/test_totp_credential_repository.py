"""Authenticator-app enrolments kept in this process, a time step claimed by exactly one caller.

What every repository does is the contract suite's
(``tests/integration/test_repository_contract.py``); this is what only the
in-process one does.
"""

from __future__ import annotations

import pytest

from tests.support.models import NOW, a_totp_credential
from xtr_security_two_factor.repository.in_memory.totp_credential_repository import (
    TotpCredentialRepository,
)

pytestmark = pytest.mark.anyio


async def test_it_hands_back_the_very_enrolment_it_was_given() -> None:
    repository = TotpCredentialRepository()
    credential = a_totp_credential(confirmed_at=NOW)

    await repository.save(credential)

    assert await repository.find("default", "ada") is credential


async def test_a_claim_through_the_held_enrolment_records_the_step_once() -> None:
    repository = TotpCredentialRepository()
    credential = a_totp_credential()
    await repository.save(credential)

    assert await repository.claim_time_step(credential, 100, NOW) is True
    assert credential.get_last_used_time_step() == 100


async def test_a_claim_through_a_copy_records_the_step_on_the_held_enrolment_too() -> None:
    repository = TotpCredentialRepository()
    held = a_totp_credential()
    copy = a_totp_credential()
    await repository.save(held)

    assert await repository.claim_time_step(copy, 100, NOW) is True
    assert held.get_last_used_time_step() == 100
    assert copy.get_last_used_time_step() == 100


async def test_its_reading_names_how_many_enrolments_it_holds_and_never_whose() -> None:
    repository = TotpCredentialRepository()
    await repository.save(a_totp_credential(user_identifier="grace"))

    assert repr(repository) == "TotpCredentialRepository(held=1)"

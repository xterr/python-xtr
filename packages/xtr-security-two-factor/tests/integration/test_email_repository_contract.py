"""The same behaviour of the email repositories, asserted against every one the package ships.

A deployment swaps one persistence for another by changing one line of
configuration, so the repositories of the email factor have to answer
identically: what a second address begun does to the first, which caller wins
a race to confirm an address, to spend a code or to count a wrong try, that
recording a use never brings back an address replaced, how issuing a code
ends the one sent before, and the boundary at which a code counts as ended.
Every assertion below runs against each implementation; the
stores an application answers for itself in the test support run beside them,
since they delegate to the shipped ones.

The stored repositories run against a real SQLite file, each read and write in
a unit of work of its own, as a deployment runs them. The races are run twice
over: once as two callers who both read before either wrote — the window a
compare-and-set closes — and once as callers let loose together.
"""

from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager
from datetime import timedelta
from typing import TYPE_CHECKING

import pytest

from tests.support.custom_repositories import (
    ApplicationEmailAuthCodeStore,
    ApplicationEmailCredentialStore,
)
from tests.support.models import EARLIER, LATER, NOW, an_email_auth_code, an_email_credential
from tests.support.orm import CONNECTION, stored
from xtr_security_two_factor.model.email_auth_code import EmailAuthCode
from xtr_security_two_factor.model.email_credential import EmailCredential
from xtr_security_two_factor.repository import in_memory, orm

if TYPE_CHECKING:
    from collections.abc import AsyncGenerator, Callable
    from contextlib import AbstractAsyncContextManager
    from pathlib import Path

    from xtr_security_two_factor.repository.email_auth_code_repository_interface import (
        EmailAuthCodeRepositoryInterface,
    )
    from xtr_security_two_factor.repository.email_credential_repository_interface import (
        EmailCredentialRepositoryInterface,
    )

    type OpenEmailCredentials = Callable[
        [Path], AbstractAsyncContextManager[EmailCredentialRepositoryInterface]
    ]
    type OpenEmailAuthCodes = Callable[
        [Path], AbstractAsyncContextManager[EmailAuthCodeRepositoryInterface]
    ]

pytestmark = pytest.mark.anyio

#: How many callers are let loose on one compare-and-set at once.
_RACERS = 5

#: How many wrong tries a code takes before it is spent, in these tests.
_MAX_ATTEMPTS = 5


@asynccontextmanager
async def _held_email_credentials(
    tmp_path: Path,
) -> AsyncGenerator[EmailCredentialRepositoryInterface]:
    del tmp_path
    yield in_memory.EmailCredentialRepository()


@asynccontextmanager
async def _own_email_credentials(
    tmp_path: Path,
) -> AsyncGenerator[EmailCredentialRepositoryInterface]:
    del tmp_path
    yield ApplicationEmailCredentialStore()


@asynccontextmanager
async def _stored_email_credentials(
    tmp_path: Path,
) -> AsyncGenerator[EmailCredentialRepositoryInterface]:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        yield orm.EmailCredentialRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            EmailCredential,
        )


@asynccontextmanager
async def _held_email_auth_codes(
    tmp_path: Path,
) -> AsyncGenerator[EmailAuthCodeRepositoryInterface]:
    del tmp_path
    yield in_memory.EmailAuthCodeRepository()


@asynccontextmanager
async def _own_email_auth_codes(
    tmp_path: Path,
) -> AsyncGenerator[EmailAuthCodeRepositoryInterface]:
    del tmp_path
    yield ApplicationEmailAuthCodeStore()


@asynccontextmanager
async def _stored_email_auth_codes(
    tmp_path: Path,
) -> AsyncGenerator[EmailAuthCodeRepositoryInterface]:
    async with stored(tmp_path) as database:
        scope_factory, connection_registry = await database.units()
        yield orm.EmailAuthCodeRepository(
            scope_factory,
            connection_registry,
            CONNECTION,
            EmailAuthCode,
        )


_EMAIL_CREDENTIALS = [_held_email_credentials, _own_email_credentials, _stored_email_credentials]
_EMAIL_AUTH_CODES = [_held_email_auth_codes, _own_email_auth_codes, _stored_email_auth_codes]


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_is_found_by_its_realm_and_user(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(
            an_email_credential(recipient="ada@example.com", created_at=EARLIER, confirmed_at=NOW),
        )
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_identifier() == "email-1"
        assert found.get_recipient() == "ada@example.com"
        assert found.get_created_at() == EARLIER
        assert found.get_confirmed_at() == NOW
        assert found.is_confirmed() is True
        assert found.get_last_used_at() is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_begun_is_found_pending_and_never_as_the_one_codes_go_to(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential(recipient="new@example.com"))
        pending = await repository.find_pending("default", "ada")

        assert await repository.find("default", "ada") is None
        assert pending is not None
        assert pending.get_recipient() == "new@example.com"
        assert pending.is_confirmed() is False


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_user_who_enrolled_no_address_has_none(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        assert await repository.find("default", "nobody") is None
        assert await repository.find_pending("default", "nobody") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_is_found_in_its_own_realm_only(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential(realm="admin", confirmed_at=NOW))
        await repository.save(an_email_credential("begun", realm="admin"))

        assert await repository.find("default", "ada") is None
        assert await repository.find_pending("default", "ada") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_begun_again_replaces_the_first_begun(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential("first"))

        await repository.save(an_email_credential("second"))
        pending = await repository.find_pending("default", "ada")

        assert pending is not None
        assert pending.get_identifier() == "second"


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_begun_leaves_the_confirmed_one_in_place(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential("working", confirmed_at=EARLIER))

        await repository.save(an_email_credential("new"))
        found = await repository.find("default", "ada")
        pending = await repository.find_pending("default", "ada")

        assert found is not None
        assert found.get_identifier() == "working"
        assert pending is not None
        assert pending.get_identifier() == "new"


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_confirming_an_address_begun_replaces_the_confirmed_one(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential("working", confirmed_at=EARLIER))
        await repository.save(an_email_credential("new", recipient="new@example.com"))
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        assert await repository.confirm(pending, NOW) is True
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_identifier() == "new"
        assert found.get_recipient() == "new@example.com"
        assert found.get_confirmed_at() == NOW
        assert await repository.find_pending("default", "ada") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_confirmation_that_wins_is_recorded_on_the_address_handed_in(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential())
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        _ = await repository.confirm(pending, NOW)

        assert pending.is_confirmed() is True
        assert pending.get_confirmed_at() == NOW


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_is_confirmed_once(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential())
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        assert await repository.confirm(pending, NOW) is True
        assert await repository.confirm(pending, LATER) is False
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_confirmed_at() == NOW


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_replaced_since_it_was_begun_is_not_confirmed(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential("working", confirmed_at=EARLIER))
        await repository.save(an_email_credential("first", recipient="first@example.com"))
        first = await repository.find_pending("default", "ada")
        assert first is not None
        await repository.save(an_email_credential("second", recipient="second@example.com"))

        assert await repository.confirm(first, NOW) is False
        found = await repository.find("default", "ada")
        pending = await repository.find_pending("default", "ada")

        assert found is not None
        assert found.get_identifier() == "working"
        assert pending is not None
        assert pending.get_identifier() == "second"
        assert first.is_confirmed() is False


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_never_stored_is_not_confirmed(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        assert await repository.confirm(an_email_credential(), NOW) is False
        assert await repository.find("default", "ada") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_of_two_callers_who_read_the_address_only_one_confirms_it(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential())
        one = await repository.find_pending("default", "ada")
        other = await repository.find_pending("default", "ada")
        assert one is not None
        assert other is not None

        confirmations = [
            await repository.confirm(one, NOW),
            await repository.confirm(other, LATER),
        ]

        assert confirmations == [True, False]


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_of_callers_let_loose_together_exactly_one_confirms_the_address(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential("working", confirmed_at=EARLIER))
        await repository.save(an_email_credential("new"))
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        confirmations = await asyncio.gather(
            *(repository.confirm(pending, NOW) for _ in range(_RACERS)),
        )
        found = await repository.find("default", "ada")

        assert sorted(confirmations) == [False] * (_RACERS - 1) + [True]
        assert found is not None
        assert found.get_identifier() == "new"


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_an_address_saved_again_keeps_what_changed_on_it(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential(confirmed_at=EARLIER))
        read = await repository.find("default", "ada")
        assert read is not None

        await repository.save(read.use(NOW))
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_last_used_at() == NOW


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_use_is_recorded_on_the_confirmed_address_and_the_one_handed_in(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential(confirmed_at=EARLIER))
        read = await repository.find("default", "ada")
        assert read is not None

        await repository.mark_used(read, NOW)
        found = await repository.find("default", "ada")

        assert found is not None
        assert found.get_last_used_at() == NOW
        assert read.get_last_used_at() == NOW


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_use_writes_the_use_alone_and_nothing_else_handed_in(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential(confirmed_at=EARLIER))
        stale = an_email_credential(recipient="stale@example.com", confirmed_at=LATER)

        await repository.mark_used(stale, NOW)
        found = await repository.find("default", "ada")

        assert found is not None
        assert (found.get_recipient(), found.get_confirmed_at()) == ("ada@example.com", EARLIER)
        assert found.get_last_used_at() == NOW


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_use_never_brings_back_an_address_replaced_since_it_was_read(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential("old", confirmed_at=EARLIER))
        old = await repository.find("default", "ada")
        assert old is not None
        await repository.save(an_email_credential("new", recipient="new@example.com"))
        new = await repository.find_pending("default", "ada")
        assert new is not None
        assert await repository.confirm(new, NOW) is True

        await repository.mark_used(old, LATER)
        found = await repository.find("default", "ada")

        assert found is not None
        assert (found.get_identifier(), found.get_recipient()) == ("new", "new@example.com")
        assert found.get_last_used_at() is None
        assert await repository.find_pending("default", "ada") is None
        assert old.get_last_used_at() is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_use_of_an_address_removed_since_writes_nothing(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential(confirmed_at=EARLIER))
        read = await repository.find("default", "ada")
        assert read is not None
        await repository.remove_all("default", "ada")

        await repository.mark_used(read, NOW)

        assert await repository.find("default", "ada") is None
        assert await repository.find_pending("default", "ada") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_use_is_never_recorded_on_an_address_begun(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential())
        pending = await repository.find_pending("default", "ada")
        assert pending is not None

        await repository.mark_used(pending, NOW)
        found = await repository.find_pending("default", "ada")

        assert found is not None
        assert found.get_last_used_at() is None
        assert await repository.find("default", "ada") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_a_removed_address_is_gone(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential(confirmed_at=NOW))
        read = await repository.find("default", "ada")
        assert read is not None

        await repository.remove(read)

        assert await repository.find("default", "ada") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_removing_an_address_that_was_replaced_leaves_its_replacement(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        first = an_email_credential("first")
        await repository.save(first)
        await repository.save(an_email_credential("second"))

        await repository.remove(first)
        pending = await repository.find_pending("default", "ada")

        assert pending is not None
        assert pending.get_identifier() == "second"


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_removing_an_address_never_stored_is_no_error(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.remove(an_email_credential(confirmed_at=NOW))

        assert await repository.find("default", "ada") is None


@pytest.mark.parametrize("open_email_credentials", _EMAIL_CREDENTIALS)
async def test_every_address_of_a_user_in_a_realm_is_forgotten_and_no_other(
    tmp_path: Path, open_email_credentials: OpenEmailCredentials
) -> None:
    async with open_email_credentials(tmp_path) as repository:
        await repository.save(an_email_credential("working", confirmed_at=EARLIER))
        await repository.save(an_email_credential("new"))
        await repository.save(an_email_credential("bob's", user_identifier="bob", confirmed_at=NOW))
        await repository.save(an_email_credential("admin", realm="admin", confirmed_at=NOW))

        await repository.remove_all("default", "ada")

        assert await repository.find("default", "ada") is None
        assert await repository.find_pending("default", "ada") is None
        assert await repository.find("default", "bob") is not None
        assert await repository.find("admin", "ada") is not None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_code_issued_is_found_live(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(
            an_email_auth_code(
                credential_identifier="email-7",
                code_hash="hash-one",
                sent_at=EARLIER,
                expires_at=LATER,
            ),
        )
        found = await repository.find_active("default", "ada", "sign_in", NOW)

        assert found is not None
        assert found.get_identifier() == "emailed-1"
        assert found.get_credential_identifier() == "email-7"
        assert found.get_purpose() == "sign_in"
        assert found.get_code_hash() == "hash-one"
        assert (found.get_sent_at(), found.get_expires_at()) == (EARLIER, LATER)
        assert found.get_attempts() == 0
        assert found.get_used_at() is None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_user_sent_nothing_has_no_code(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        assert await repository.find_active("default", "nobody", "sign_in", NOW) is None
        assert await repository.find_last("default", "nobody", "sign_in") is None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_code_is_found_for_its_own_user_realm_and_purpose_only(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())

        assert await repository.find_active("default", "bob", "sign_in", NOW) is None
        assert await repository.find_active("admin", "ada", "sign_in", NOW) is None
        assert await repository.find_active("default", "ada", "enrollment", NOW) is None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_issuing_a_code_spends_the_one_sent_before_for_that_purpose(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code("first", sent_at=EARLIER, expires_at=LATER))
        first = await repository.find_active("default", "ada", "sign_in", NOW)
        assert first is not None

        await repository.issue(an_email_auth_code("second", sent_at=NOW))
        found = await repository.find_active("default", "ada", "sign_in", NOW)

        assert found is not None
        assert found.get_identifier() == "second"
        assert await repository.spend(first, NOW) is False


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_issuing_a_code_leaves_the_codes_of_another_purpose_alive(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code("enrolling", purpose="enrollment"))

        await repository.issue(an_email_auth_code("signing-in", purpose="sign_in"))
        enrolling = await repository.find_active("default", "ada", "enrollment", NOW)

        assert enrolling is not None
        assert enrolling.get_identifier() == "enrolling"


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_the_code_sent_last_is_found_spent_or_not(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code("earlier", sent_at=EARLIER))
        await repository.issue(an_email_auth_code("later", sent_at=NOW))
        read = await repository.find_active("default", "ada", "sign_in", NOW)
        assert read is not None
        _ = await repository.spend(read, NOW)

        last = await repository.find_last("default", "ada", "sign_in")

        assert last is not None
        assert last.get_identifier() == "later"
        assert last.get_used_at() == NOW


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_code_that_ended_is_not_live_and_still_the_last_one_sent(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(
            an_email_auth_code(sent_at=EARLIER - timedelta(minutes=10), expires_at=EARLIER),
        )

        assert await repository.find_active("default", "ada", "sign_in", NOW) is None
        assert await repository.find_last("default", "ada", "sign_in") is not None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_code_ending_this_very_instant_is_still_live(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code(sent_at=EARLIER, expires_at=NOW))

        assert await repository.find_active("default", "ada", "sign_in", NOW) is not None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_code_is_spent_once(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None

        assert await repository.spend(code, NOW) is True
        assert await repository.spend(code, NOW) is False
        assert await repository.find_active("default", "ada", "sign_in", NOW) is None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_spend_that_wins_is_recorded_on_the_code_handed_in(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None

        _ = await repository.spend(code, NOW)

        assert code.get_used_at() == NOW


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_code_never_stored_is_not_spent(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        assert await repository.spend(an_email_auth_code(), NOW) is False


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_of_two_callers_who_read_a_code_only_one_spends_it(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        one = await repository.find_active("default", "ada", "sign_in", NOW)
        other = await repository.find_active("default", "ada", "sign_in", NOW)
        assert one is not None
        assert other is not None

        spends = [await repository.spend(one, NOW), await repository.spend(other, NOW)]

        assert spends == [True, False]


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_of_callers_let_loose_together_exactly_one_spends_a_code(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None

        spends = await asyncio.gather(*(repository.spend(code, NOW) for _ in range(_RACERS)))

        assert sorted(spends) == [False] * (_RACERS - 1) + [True]


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_wrong_try_is_counted_against_the_code(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None

        assert await repository.record_failure(code, _MAX_ATTEMPTS, NOW) == 1
        found = await repository.find_active("default", "ada", "sign_in", NOW)

        assert found is not None
        assert found.get_attempts() == 1
        assert code.get_attempts() == 1


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_the_last_wrong_try_allowed_spends_the_code(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None

        counted = [
            await repository.record_failure(code, _MAX_ATTEMPTS, NOW) for _ in range(_MAX_ATTEMPTS)
        ]
        last = await repository.find_last("default", "ada", "sign_in")

        assert counted == [1, 2, 3, 4, 5]
        assert await repository.find_active("default", "ada", "sign_in", NOW) is None
        assert last is not None
        assert last.get_used_at() == NOW
        assert code.is_used() is True
        assert await repository.spend(code, NOW) is False


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_wrong_try_against_a_spent_code_counts_nothing(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None
        _ = await repository.spend(code, NOW)

        assert await repository.record_failure(code, _MAX_ATTEMPTS, NOW) == 0
        last = await repository.find_last("default", "ada", "sign_in")

        assert last is not None
        assert last.get_attempts() == 0


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_wrong_try_against_a_code_never_stored_counts_nothing(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        assert await repository.record_failure(an_email_auth_code(), _MAX_ATTEMPTS, NOW) == 0


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_of_wrong_tries_let_loose_together_no_more_are_counted_than_allowed(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code())
        code = await repository.find_active("default", "ada", "sign_in", NOW)
        assert code is not None
        tries = _MAX_ATTEMPTS + 3

        counted = await asyncio.gather(
            *(repository.record_failure(code, _MAX_ATTEMPTS, NOW) for _ in range(tries)),
        )

        assert sorted(counted) == [0, 0, 0, 1, 2, 3, 4, 5]
        assert await repository.find_active("default", "ada", "sign_in", NOW) is None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_every_code_of_a_user_in_a_realm_is_forgotten_and_no_other(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code("signing-in"))
        await repository.issue(an_email_auth_code("enrolling", purpose="enrollment"))
        await repository.issue(an_email_auth_code("bob's", user_identifier="bob"))
        await repository.issue(an_email_auth_code("admin", realm="admin"))

        await repository.remove_all("default", "ada")

        assert await repository.find_last("default", "ada", "sign_in") is None
        assert await repository.find_last("default", "ada", "enrollment") is None
        assert await repository.find_last("default", "bob", "sign_in") is not None
        assert await repository.find_last("admin", "ada", "sign_in") is not None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_the_codes_that_ended_are_swept_and_counted(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(
            an_email_auth_code(
                "ended",
                sent_at=EARLIER - timedelta(minutes=10),
                expires_at=EARLIER,
            ),
        )
        await repository.issue(an_email_auth_code("live", purpose="enrollment", expires_at=LATER))

        cleared = await repository.clear_expired(NOW)

        assert cleared == 1
        assert await repository.find_last("default", "ada", "sign_in") is None
        assert await repository.find_last("default", "ada", "enrollment") is not None


@pytest.mark.parametrize("open_email_auth_codes", _EMAIL_AUTH_CODES)
async def test_a_code_ending_this_very_instant_is_kept_by_the_sweep(
    tmp_path: Path, open_email_auth_codes: OpenEmailAuthCodes
) -> None:
    async with open_email_auth_codes(tmp_path) as repository:
        await repository.issue(an_email_auth_code(sent_at=EARLIER, expires_at=NOW))

        assert await repository.clear_expired(NOW) == 0
        assert await repository.find_last("default", "ada", "sign_in") is not None

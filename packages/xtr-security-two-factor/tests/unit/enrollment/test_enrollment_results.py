"""What an enrolment page shows, once, of the last action a form posted."""

from __future__ import annotations

import pytest
from xtr_http_foundation import MemorySessionStorage, Session

from xtr_security_two_factor.enrollment._enrollment_results import (
    EnrollmentResult,
    drop_expired_result,
    forget_send_failure,
    keep_result,
    take_result,
)

pytestmark = pytest.mark.anyio


async def test_an_ended_outcome_is_dropped_unread() -> None:
    session = Session(MemorySessionStorage())
    await keep_result(session, EnrollmentResult("b", backup_codes=("x",)), expires_at=100)

    await drop_expired_result(session, 100)

    assert await session.has("_two_factor.enrollment_result") is False


@pytest.mark.parametrize("expires_at", [None, 101])
async def test_an_outcome_not_ended_is_kept_for_the_page(expires_at: int | None) -> None:
    session = Session(MemorySessionStorage())
    kept = EnrollmentResult("b", outcome="generated")
    await keep_result(session, kept, expires_at=expires_at)

    await drop_expired_result(session, 100)

    assert await take_result(session, 100) == kept


async def test_an_outcome_kept_is_read_once() -> None:
    session = Session(MemorySessionStorage())
    kept = EnrollmentResult("a", error="too_soon", retry_after=30)
    await keep_result(session, kept)

    assert await take_result(session, 0) == kept
    assert await take_result(session, 0) is None


async def test_a_send_failure_kept_is_forgotten_once_a_code_went_out() -> None:
    session = Session(MemorySessionStorage())
    await keep_result(session, EnrollmentResult("resend", error="send_failed"))

    await forget_send_failure(session)

    assert await take_result(session, 0) is None


@pytest.mark.parametrize(
    "kept",
    [
        EnrollmentResult("resend", error="too_soon", retry_after=30),
        EnrollmentResult("b", outcome="generated"),
    ],
)
async def test_an_outcome_other_than_a_send_failure_is_kept_once_a_code_went_out(
    kept: EnrollmentResult,
) -> None:
    session = Session(MemorySessionStorage())
    await keep_result(session, kept)

    await forget_send_failure(session)

    assert await take_result(session, 0) == kept


async def test_backup_codes_are_read_until_their_outcome_ends() -> None:
    session = Session(MemorySessionStorage())
    kept = EnrollmentResult("b", outcome="generated", backup_codes=("x", "y"))
    await keep_result(session, kept, expires_at=100)

    assert await take_result(session, 99) == kept


async def test_an_outcome_that_ended_is_dropped_unread() -> None:
    session = Session(MemorySessionStorage())
    await keep_result(session, EnrollmentResult("b", backup_codes=("x",)), expires_at=100)

    assert await take_result(session, 100) is None
    assert await take_result(session, 0) is None


@pytest.mark.parametrize("kept", ["garbled", {"outcome": "removed"}])
async def test_something_else_kept_under_the_key_reads_as_nothing(kept: object) -> None:
    session = Session(MemorySessionStorage())
    await session.set("_two_factor.enrollment_result", kept)

    assert await take_result(session, 0) is None
